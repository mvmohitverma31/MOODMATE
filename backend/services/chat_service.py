import json
import os
import re
import time
from typing import Any

import requests
from database import fetch_recent_messages, fetch_recent_emotions, fetch_monthly_emotions
from models import ChatTurn
from prompts import (
    DEFAULT_ANALYSIS,
    DEFAULT_SCORES,
    EMOTION_COLORS,
    FALLBACK_REPLY,
    NEGATIVE_ANALYSIS_HINTS,
    NEGATIVE_EMOTIONS,
    POSITIVE_ANALYSIS_HINTS,
    POSITIVE_EMOTIONS,
    Q_KEYS,
    RESPONSE_SCHEMA,
    SYSTEM_PROMPT,
    UI_EMOTION_COLORS,
    UI_EMOTION_MAP,
)
from services.emotion_services import (
    EMOTION_CALIBRATION,
    EMOTION_NAMES,
    MODEL_METADATA,
    predict_emotions,
)

PRIMARY_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
SECONDARY_API_KEY = os.getenv("GEMINI_API_KEY_BACKUP", "").strip()
API_KEYS = [key for key in [PRIMARY_API_KEY, SECONDARY_API_KEY] if key]

PRIMARY_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
MODEL_CANDIDATES = [
    PRIMARY_MODEL,
    os.getenv("GEMINI_FALLBACK_MODEL", "gemini-2.5-flash-lite"),
    os.getenv("GEMINI_FALLBACK_MODEL_2", "gemini-2.0-flash"),
]


def group_emotions(emotions: dict[str, float]) -> dict[str, float]:
    grouped = {}
    for ui_label, raw_keys in UI_EMOTION_MAP.items():
        grouped[ui_label] = max((float(emotions.get(r, 0.0)) for r in raw_keys), default=0.0)
    return grouped


def round_emotions(emotions: dict[str, float]) -> dict[str, float]:
    return {key: round(float(value), 4) for key, value in emotions.items()}


def sort_emotions(emotions: dict[str, float], color_map: dict = None) -> list[dict[str, Any]]:
    if color_map is None:
        color_map = EMOTION_COLORS
    return [
        {
            "name": name,
            "value": round(float(value), 4),
            "color": color_map.get(name, "#94a3b8"),
        }
        for name, value in sorted(emotions.items(), key=lambda item: item[1], reverse=True)
    ]


def average_emotions(rows: list[dict[str, Any]], keys: list[str] = None) -> dict[str, float]:
    if keys is None:
        keys = EMOTION_NAMES
    if not rows:
        return {emotion: 0.0 for emotion in keys}

    return {
        emotion: sum(float(row.get(emotion, 0.0)) for row in rows) / len(rows)
        for emotion in keys
    }


def blend_emotions(
    previous: dict[str, float],
    current: dict[str, float],
    old_weight: float = 0.7,
    new_weight: float = 0.3,
    keys: list[str] = None,
) -> dict[str, float]:
    if keys is None:
        keys = EMOTION_NAMES
    return {
        emotion: (old_weight * float(previous.get(emotion, 0.0)))
        + (new_weight * float(current.get(emotion, 0.0)))
        for emotion in keys
    }


def amplify_emotions(emotions: dict[str, float]) -> dict[str, float]:
    if not emotions:
        return {}

    minimum = min(emotions.values())
    adjusted = {emotion: max(float(value) - minimum, 0.01) for emotion, value in emotions.items()}
    total = sum(adjusted.values())
    normalized = {emotion: value / total for emotion, value in adjusted.items()}
    sharpened = {emotion: value**0.72 for emotion, value in normalized.items()}
    sharpened_total = sum(sharpened.values())
    return {emotion: value / sharpened_total for emotion, value in sharpened.items()}


def describe_trend(delta: float) -> str:
    if delta > 0.05:
        return "up"
    if delta < -0.05:
        return "down"
    return "steady"


def build_trend(
    current: dict[str, float],
    previous_average: dict[str, float],
    keys: list[str] = None,
    color_map: dict = None,
) -> dict[str, Any]:
    if keys is None:
        keys = EMOTION_NAMES
    if color_map is None:
        color_map = EMOTION_COLORS
    changes = []
    for emotion in keys:
        delta = float(current.get(emotion, 0.0)) - float(previous_average.get(emotion, 0.0))
        changes.append({
            "emotion": emotion,
            "delta": round(delta, 4),
            "direction": describe_trend(delta),
            "color": color_map.get(emotion, "#94a3b8"),
        })

    changes.sort(key=lambda item: abs(item["delta"]), reverse=True)
    main_change = changes[0] if changes else {"emotion": "calm", "delta": 0.0, "direction": "steady"}
    if main_change["direction"] == "up":
        insight = f"{main_change['emotion'].title()} is trending slightly higher in recent dialogue."
    elif main_change["direction"] == "down":
        insight = f"{main_change['emotion'].title()} appears to be softening compared to earlier messages."
    else:
        insight = f"{main_change['emotion'].title()} has remained relatively steady throughout."

    return {
        "dominant_emotion": max(current, key=current.get) if current else "none",
        "direction": main_change["direction"],
        "delta": main_change["delta"],
        "insight": insight,
        "changes": changes[:5],
    }


def build_monthly_summary(rows: list[dict[str, Any]], keys: list[str] = None) -> dict[str, Any]:
    if keys is None:
        keys = EMOTION_NAMES
    if not rows:
        return {
            "dominant_emotion": "none",
            "average_intensity": 0.0,
            "message_count": 0,
            "summary": "Monthly insights will form as you continue checking in.",
        }

    averages = average_emotions(rows, keys)
    dominant_emotion = max(averages, key=averages.get)
    average_intensity = sum(averages.values()) / len(averages)
    return {
        "dominant_emotion": dominant_emotion,
        "average_intensity": round(average_intensity, 4),
        "message_count": len(rows),
        "summary": f"{dominant_emotion} has been the most prevalent emotional pattern across {len(rows)} tracked messages.",
    }


def build_chart_segments(
    emotions: dict[str, float], keys: list[str] = None, color_map: dict = None
) -> list[dict[str, Any]]:
    if keys is None:
        keys = EMOTION_NAMES
    if color_map is None:
        color_map = EMOTION_COLORS
    total = sum(max(float(value), 0.0) for value in emotions.values())
    if total <= 0:
        total = float(len(keys))
        emotions = {emotion: 1.0 for emotion in keys}

    return [
        {
            "name": emotion,
            "value": round(float(value), 4),
            "percent": round((float(value) / total) * 100, 2),
            "color": color_map.get(emotion, "#94a3b8"),
        }
        for emotion, value in sorted(emotions.items(), key=lambda item: item[1], reverse=True)
    ]


def build_dashboard(user_id: int, current_emotions: dict[str, float]) -> dict[str, Any]:
    recent_rows = fetch_recent_emotions(user_id, limit=6)
    monthly_rows = fetch_monthly_emotions(user_id)

    for r in recent_rows:
        r.update(group_emotions(r))
    for r in monthly_rows:
        r.update(group_emotions(r))

    current_ui = group_emotions(current_emotions)
    ui_keys = list(UI_EMOTION_MAP.keys())

    if len(recent_rows) > 1:
        previous_rows = recent_rows[:-1]
        previous_average = average_emotions(previous_rows, ui_keys)
        smoothed = blend_emotions(previous_average, current_ui, keys=ui_keys)
        trend = build_trend(current_ui, previous_average, keys=ui_keys, color_map=UI_EMOTION_COLORS)
    else:
        smoothed = current_ui
        trend = {
            "dominant_emotion": max(current_ui, key=current_ui.get) if current_ui else "none",
            "direction": "steady",
            "delta": 0.0,
            "insight": "Initial emotional baseline recorded for this session.",
            "changes": [],
        }

    return {
        "smoothed_emotions": smoothed,
        "trend": trend,
        "monthly_summary": build_monthly_summary(monthly_rows, keys=ui_keys),
    }


def fallback_response(*, error: str | None = None) -> dict[str, Any]:
    payload = {
        "reply": FALLBACK_REPLY,
        "analysis": DEFAULT_ANALYSIS.copy(),
        "scores": DEFAULT_SCORES.copy(),
        "status": "fallback",
        "source": "backend_fallback",
    }
    if error:
        payload["error"] = error
    return payload


def normalize_analysis(analysis: Any) -> dict[str, Any]:
    normalized = DEFAULT_ANALYSIS.copy()
    if not isinstance(analysis, dict):
        return normalized

    emotions = analysis.get("emotion", [])
    if isinstance(emotions, str):
        emotions = [emotions]
    elif not isinstance(emotions, list):
        emotions = []
    normalized["emotion"] = [str(item).strip() for item in emotions if str(item).strip()]

    for key in ("intensity", "intent", "risk_level"):
        value = analysis.get(key)
        if isinstance(value, str) and value.strip():
            normalized[key] = value.strip().lower()
    return normalized


def rebalance_emotions_from_analysis(
    emotions: dict[str, float], analysis: dict[str, Any]
) -> dict[str, float]:
    if not emotions:
        return {}

    adjusted = {name: float(value) for name, value in emotions.items()}
    analysis_emotions = {
        str(item).strip().lower()
        for item in analysis.get("emotion", [])
        if str(item).strip()
    }

    negative_hits = analysis_emotions & NEGATIVE_ANALYSIS_HINTS
    positive_hits = analysis_emotions & POSITIVE_ANALYSIS_HINTS

    if negative_hits and not positive_hits:
        for emotion, factor in {
            "excitement": 0.18,
            "gratitude": 0.55,
            "calm": 0.52,
            "confidence": 0.62,
            "hope": 0.72,
        }.items():
            if emotion in adjusted:
                adjusted[emotion] *= factor

    if {"nervous", "anxious", "anxiety", "fear", "stress", "stressed"} & analysis_emotions:
        if "excitement" in adjusted:
            adjusted["excitement"] *= 0.1
        if "anxiety" in adjusted:
            adjusted["anxiety"] = min(1.0, adjusted["anxiety"] * 1.12)
        if "stress" in adjusted:
            adjusted["stress"] = min(1.0, adjusted["stress"] * 1.08)
        if "fear" in adjusted:
            adjusted["fear"] = min(1.0, adjusted["fear"] * 1.08)

    if positive_hits and not negative_hits:
        for emotion, factor in {
            "fear": 0.6,
            "guilt": 0.55,
            "shame": 0.55,
            "anger": 0.7,
            "frustration": 0.72,
        }.items():
            if emotion in adjusted:
                adjusted[emotion] *= factor

    return adjusted


def normalize_q_scores(scores: Any) -> dict[str, float]:
    normalized = DEFAULT_SCORES.copy()
    if not isinstance(scores, dict):
        return normalized

    for key in Q_KEYS:
        value = scores.get(key, normalized[key])
        try:
            numeric = float(value)
        except (TypeError, ValueError):
            numeric = normalized[key]
        normalized[key] = min(5.0, max(1.0, round(numeric, 3)))
    return normalized


def clean_reply_text(text: str) -> str:
    cleaned = " ".join(str(text).strip().split())
    cleaned = re.sub(r"\s+([,.!?;:])", r"\1", cleaned)
    cleaned = cleaned.strip(" \t\r\n\"'")

    if not cleaned:
        return ""

    if cleaned[-1].isalnum():
        cleaned = f"{cleaned}."

    return cleaned


def looks_incomplete_reply(text: str) -> bool:
    cleaned = str(text).strip()
    if not cleaned:
        return True

    lowered = cleaned.lower()
    incomplete_endings = (
        " and", " or", " but", " because", " so", " if", " when", " that",
        " which", " with", " about", " for", " to", " of", " in", " on",
        " at", " it", " it's", " its", " this", " totally", " really", " very",
    )

    if cleaned.endswith("..."):
        return True

    if cleaned[-1] not in ".!?":
        return True

    return any(lowered.endswith(ending) for ending in incomplete_endings)


def normalize_reply_payload(
    payload: Any, *, source: str, status: str = "success"
) -> dict[str, Any]:
    if isinstance(payload, str):
        text = clean_reply_text(payload)
        if not text:
            return fallback_response(error="empty_string_payload")
        return {
            "reply": text,
            "analysis": DEFAULT_ANALYSIS.copy(),
            "scores": DEFAULT_SCORES.copy(),
            "status": status,
            "source": source,
        }

    if not isinstance(payload, dict):
        return fallback_response(error="unexpected_payload_type")

    reply_text = payload.get("reply")
    if not isinstance(reply_text, str) or not reply_text.strip():
        return fallback_response(error="missing_reply_text")

    return {
        "reply": clean_reply_text(reply_text),
        "analysis": normalize_analysis(payload.get("analysis")),
        "scores": normalize_q_scores(payload.get("scores")),
        "status": payload.get("status") if isinstance(payload.get("status"), str) else status,
        "source": payload.get("source") if isinstance(payload.get("source"), str) else source,
    }


def extract_json_block(raw_text: str) -> dict[str, Any] | None:
    raw_text = raw_text.strip()
    if not raw_text:
        return None

    try:
        parsed = json.loads(raw_text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    decoder = json.JSONDecoder()
    for start in (match.start() for match in re.finditer(r"\{", raw_text)):
        try:
            parsed, _ = decoder.raw_decode(raw_text[start:])
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            continue
    return None


def extract_partial_reply_text(raw_text: str) -> str | None:
    text = raw_text.strip()
    if not text:
        return None

    reply_match = re.search(r'"reply"\s*:\s*"', text)
    if not reply_match:
        return None

    start = reply_match.end()
    buffer: list[str] = []
    escaped = False

    for char in text[start:]:
        if escaped:
            buffer.append(char)
            escaped = False
            continue
        if char == "\\":
            escaped = True
            continue
        if char == '"':
            break
        buffer.append(char)

    candidate = "".join(buffer).strip()
    if not candidate:
        return None

    try:
        candidate = bytes(candidate, "utf-8").decode("unicode_escape")
    except UnicodeDecodeError:
        pass

    cleaned = clean_reply_text(candidate)
    return cleaned or None


def extract_candidate_text(result: dict[str, Any]) -> str:
    candidates = result.get("candidates")
    if not isinstance(candidates, list) or not candidates:
        return ""

    candidate = candidates[0]
    if not isinstance(candidate, dict):
        return ""

    content = candidate.get("content", {})
    if not isinstance(content, dict):
        return ""

    parts = content.get("parts", [])
    if not isinstance(parts, list):
        return ""

    texts = []
    for part in parts:
        if isinstance(part, dict):
            text = part.get("text")
            if isinstance(text, str) and text.strip():
                texts.append(text.strip())
    return "\n".join(texts).strip()


def build_contents(
    history: list[ChatTurn],
    latest_text: str,
    stored_messages: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    contents = []
    if stored_messages:
        for item in stored_messages:
            text = str(item.get("message_text", "")).strip()
            if not text:
                continue
            role = "model" if item.get("sender") == "bot" else "user"
            contents.append({"role": role, "parts": [{"text": text}]})
    for turn in history:
        role = "model" if turn.role == "model" else "user"
        text = turn.text.strip()
        if text:
            contents.append({"role": role, "parts": [{"text": text}]})
    contents.append({"role": "user", "parts": [{"text": latest_text.strip()}]})
    return contents


def should_retry(response: requests.Response) -> bool:
    return response.status_code in {408, 500, 502, 503, 504}


def should_try_next_model(response: requests.Response) -> bool:
    return response.status_code in {503, 404}


def model_url(model_name: str) -> str:
    return f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"


def key_label(api_key: str) -> str:
    if api_key == PRIMARY_API_KEY:
        return "primary_key"
    if api_key == SECONDARY_API_KEY:
        return "backup_key"
    return "extra_key"


def request_gemini(payload: dict[str, Any]) -> tuple[dict[str, Any], str, str]:
    last_error = None
    for api_key in API_KEYS:
        for model_name in dict.fromkeys(MODEL_CANDIDATES):
            if not model_name:
                continue
            for attempt in range(3):
                try:
                    response = requests.post(
                        model_url(model_name),
                        params={"key": api_key},
                        headers={"Content-Type": "application/json"},
                        json=payload,
                        timeout=30,
                    )
                    if response.ok:
                        return response.json(), model_name, key_label(api_key)

                    last_error = (
                        f"key={key_label(api_key)} model={model_name} "
                        f"status={response.status_code} body={response.text[:300]}"
                    )
                    print(f"GEMINI ERROR attempt {attempt + 1}: {last_error}")

                    if response.status_code == 429:
                        break
                    if should_try_next_model(response):
                        break
                    if not should_retry(response):
                        raise requests.RequestException(last_error)
                except requests.RequestException as exc:
                    last_error = str(exc)
                    print(f"REQUEST ERROR attempt {attempt + 1}: {last_error}")
                    if "status=429" in last_error or "429" in last_error:
                        break
                if attempt < 2:
                    time.sleep(1.2 * (attempt + 1))
    raise requests.RequestException(last_error or "unknown_gemini_error")


def get_ai_reply(user_text: str, history: list[ChatTurn], user_id: int) -> dict[str, Any]:
    if not API_KEYS:
        return fallback_response(error="missing_api_key")

    stored_messages = []
    try:
        if not history:
            stored_messages = fetch_recent_messages(user_id, limit=8)
    except Exception as exc:
        print(f"DB MEMORY ERROR: {exc}")

    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": build_contents(history, user_text, stored_messages),
        "generationConfig": {
            "response_mime_type": "application/json",
            "response_schema": RESPONSE_SCHEMA,
            "temperature": 0.7,
            "topP": 0.95,
            "maxOutputTokens": 900,
        },
    }

    last_error = "unknown_ai_reply_error"

    for parse_attempt in range(2):
        try:
            result, used_model, used_key = request_gemini(payload)
        except requests.RequestException as exc:
            last_error = str(exc)
            if parse_attempt == 0:
                continue
            return fallback_response(error=last_error)
        except ValueError as exc:
            print(f"JSON RESPONSE ERROR: {exc}")
            last_error = "invalid_api_json"
            if parse_attempt == 0:
                continue
            return fallback_response(error=last_error)

        if isinstance(result, dict) and "error" in result:
            print(f"API ERROR: {result['error']}")
            last_error = str(result["error"])
            if parse_attempt == 0:
                continue
            return fallback_response(error=last_error)

        raw_text = extract_candidate_text(result)
        if not raw_text:
            last_error = "empty_candidate_text"
            if parse_attempt == 0:
                continue
            return fallback_response(error=last_error)

        source = f"gemini:{used_key}:{used_model}"
        parsed_payload = extract_json_block(raw_text)
        if parsed_payload is not None:
            normalized = normalize_reply_payload(parsed_payload, source=f"{source}:json")
            if not looks_incomplete_reply(normalized["reply"]):
                return normalized
            last_error = "incomplete_json_reply"
            if parse_attempt == 0:
                continue
            return fallback_response(error=last_error)

        salvaged_reply = extract_partial_reply_text(raw_text)
        if salvaged_reply and not looks_incomplete_reply(salvaged_reply):
            return normalize_reply_payload(
                {
                    "reply": salvaged_reply,
                    "analysis": DEFAULT_ANALYSIS.copy(),
                    "scores": DEFAULT_SCORES.copy(),
                },
                source=f"{source}:json_salvage",
                status="partial",
            )

        if raw_text.strip().startswith("{"):
            last_error = "malformed_json_candidate"
            if parse_attempt == 0:
                continue
            return fallback_response(error=last_error)

        normalized_text = normalize_reply_payload(
            {"reply": raw_text, "analysis": DEFAULT_ANALYSIS.copy(), "scores": DEFAULT_SCORES.copy()},
            source=f"{source}:text",
            status="partial",
        )
        if not looks_incomplete_reply(normalized_text["reply"]):
            return normalized_text

        last_error = "incomplete_text_reply"
        if parse_attempt == 0:
            continue
        return fallback_response(error=last_error)

    return fallback_response(error=last_error)
