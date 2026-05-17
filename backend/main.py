import json
import os
from datetime import datetime
from pathlib import Path
import re
import time
from typing import Any

import mysql.connector
import requests
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from services.emotion_services import EMOTION_CALIBRATION, EMOTION_NAMES, MODEL_METADATA, predict_emotions

Q_KEYS = [f"q{i}" for i in range(1, 31)]
QUESTION_MAP = {
    "q1": "emotionally low without a clear reason",
    "q2": "small inconveniences make me irritated or angry",
    "q3": "small problems easily frustrate or anger me",
    "q4": "I hold onto negative thoughts for a long time",
    "q5": "I feel mentally exhausted even when I have not done much",
    "q6": "I struggle to control my anger or irritation",
    "q7": "I feel disconnected from people around me",
    "q8": "I lose motivation when things do not go as planned",
    "q9": "I overthink past situations frequently",
    "q10": "I avoid confronting problems and prefer ignoring them",
    "q11": "I feel overwhelmed by responsibilities",
    "q12": "I usually stay calm during stressful situations",
    "q13": "I can identify what affects my mood",
    "q14": "I handle challenges in a logical way",
    "q15": "my daily routine feels repetitive or monotonous",
    "q16": "I go through my day on autopilot without much engagement",
    "q17": "I adapt easily to changes",
    "q18": "I go through my day on autopilot without much engagement",
    "q19": "I manage my time effectively",
    "q20": "I recognize patterns in my behavior",
    "q21": "I take responsibility for my emotional reactions",
    "q22": "I generally feel positive about my life",
    "q23": "I feel motivated to improve myself",
    "q24": "I recover quickly after setbacks",
    "q25": "I enjoy interacting with others",
    "q26": "I feel confident in handling difficulties",
    "q27": "I feel satisfied with my personal growth",
    "q28": "I look forward to future goals",
    "q29": "I actively work on building good habits",
    "q30": "I feel emotionally balanced",
}
EMOTION_COLORS = {
    "stress": "#f97316",
    "anxiety": "#f59e0b",
    "sadness": "#60a5fa",
    "anger": "#ef4444",
    "loneliness": "#8b5cf6",
    "overwhelm": "#fb7185",
    "boredom": "#94a3b8",
    "calm": "#14b8a6",
    "confidence": "#22c55e",
    "hope": "#84cc16",
    "fear": "#7c3aed",
    "guilt": "#a78bfa",
    "shame": "#c084fc",
    "frustration": "#f43f5e",
    "excitement": "#eab308",
    "gratitude": "#10b981",
}

UI_EMOTION_MAP = {
    "Anxiety": ["stress", "anxiety", "fear", "overwhelm"],
    "Sadness": ["sadness", "loneliness", "guilt", "shame"],
    "Anger": ["anger", "frustration"],
    "Positive": ["excitement", "gratitude", "hope", "confidence"],
    "Calm": ["calm"],
    "Disengaged": ["boredom"],
}
UI_EMOTION_COLORS = {
    "Anxiety": "#f59e0b",
    "Sadness": "#60a5fa",
    "Anger": "#ef4444",
    "Positive": "#22c55e",
    "Calm": "#14b8a6",
    "Disengaged": "#94a3b8",
}

def group_emotions(emotions: dict[str, float]) -> dict[str, float]:
    grouped = {}
    for ui, raws in UI_EMOTION_MAP.items():
        grouped[ui] = max((float(emotions.get(r, 0.0)) for r in raws), default=0.0)
    return grouped

POSITIVE_EMOTIONS = {"calm", "confidence", "hope", "excitement", "gratitude"}
NEGATIVE_EMOTIONS = {
    "stress",
    "anxiety",
    "sadness",
    "anger",
    "loneliness",
    "overwhelm",
    "boredom",
    "fear",
    "guilt",
    "shame",
    "frustration",
}
NEGATIVE_ANALYSIS_HINTS = {
    "stress",
    "stressed",
    "anxiety",
    "anxious",
    "fear",
    "afraid",
    "nervous",
    "panic",
    "panicked",
    "sad",
    "sadness",
    "angry",
    "anger",
    "overwhelmed",
    "overwhelm",
    "guilt",
    "guilty",
    "shame",
    "ashamed",
    "frustrated",
    "frustration",
    "embarrassed",
    "embarrassment",
}
POSITIVE_ANALYSIS_HINTS = {
    "calm",
    "confident",
    "confidence",
    "hope",
    "hopeful",
    "excited",
    "excitement",
    "grateful",
    "gratitude",
    "happy",
    "joy",
    "joyful",
    "relieved",
}


def load_local_env() -> None:
    env_paths = [
        Path(__file__).resolve().parents[1] / ".env",
        Path(__file__).resolve().parent / ".env",
    ]

    for env_path in env_paths:
        if not env_path.exists():
            continue

        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue

            key, value = line.split("=", 1)
            os.environ[key.strip()] = value.strip().strip("\"'")
        break


load_local_env()

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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
DB_HOST = os.getenv("MYSQL_HOST", "localhost")
DB_USER = os.getenv("MYSQL_USER", "root")
DB_PASSWORD = os.getenv("MYSQL_PASSWORD", "mannu")
DB_NAME = os.getenv("MYSQL_DATABASE", "emotion_app")
FALLBACK_REPLY = "I'm having trouble reaching the AI service right now, but I'm still here with you. Please try again in a moment."
DEFAULT_ANALYSIS = {
    "emotion": [],
    "intensity": "unknown",
    "intent": "unknown",
    "risk_level": "unknown",
}
DEFAULT_SCORES = {key: 3.0 for key in Q_KEYS}
RESPONSE_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "reply": {"type": "STRING"},
        "analysis": {
            "type": "OBJECT",
            "properties": {
                "emotion": {"type": "ARRAY", "items": {"type": "STRING"}},
                "intensity": {"type": "STRING"},
                "intent": {"type": "STRING"},
                "risk_level": {"type": "STRING"},
            },
            "required": ["emotion", "intensity", "intent", "risk_level"],
        },
        "scores": {
            "type": "OBJECT",
            "properties": {key: {"type": "NUMBER"} for key in Q_KEYS},
            "required": Q_KEYS,
        },
    },
    "required": ["reply", "analysis", "scores"],
}
QUESTION_BLOCK = "\n".join([f"- {key}: {label}" for key, label in QUESTION_MAP.items()])
SYSTEM_PROMPT = f"""
You are MoodMate, a warm and emotionally intelligent AI chat companion.

Your job:
- respond naturally to the user's actual message
- use the conversation history so replies feel context-aware
- sound human, supportive, and specific
- if the user asks for signs, reasons, or explanations, answer directly and clearly
- format longer answers so they are easy to read, using short paragraphs or short bullet points when helpful
- infer q1 to q30 survey-style self-report scores from the user's latest message and recent context
- use a 1 to 5 scale where 1 means strongly disagree and 5 means strongly agree
- if information is unclear, choose a reasonable middle value instead of omitting a score
- do not confuse negative activation with positive activation; nervousness, panic, embarrassment, dread, or pressure before a presentation should usually increase anxiety, stress, fear, overwhelm, or shame, not excitement, unless the user also clearly expresses eagerness, enthusiasm, anticipation, or enjoyment
- infer positive states conservatively; only score calm, excitement, confidence, hope, or gratitude high when the user's words actually support those states
- if there is any self-harm or suicide risk, make the reply supportive, direct, and safety-oriented

Survey meanings:
{QUESTION_BLOCK}

Return only JSON matching the requested schema.
""".strip()


class ChatTurn(BaseModel):
    role: str
    text: str


class Message(BaseModel):
    text: str
    user_id: int = 1
    history: list[ChatTurn] = Field(default_factory=list)


@app.on_event("startup")
def startup() -> None:
    try:
        ensure_database()
    except mysql.connector.Error as exc:
        print(f"DB STARTUP ERROR: {exc}")


@app.get("/")
def test():
    return {"message": "working"}


@app.get("/diagnostics/model")
def model_diagnostics():
    metrics = MODEL_METADATA.get("metrics", {})
    weakest_emotions = sorted(
        (
            {"emotion": emotion, "r2": round(float(score), 4)}
            for emotion, score in metrics.get("per_emotion_r2", {}).items()
        ),
        key=lambda item: item["r2"],
    )[:5]
    strongest_emotions = sorted(
        (
            {"emotion": emotion, "r2": round(float(score), 4)}
            for emotion, score in metrics.get("per_emotion_r2", {}).items()
        ),
        key=lambda item: item["r2"],
        reverse=True,
    )[:5]

    return {
        "status": "ok",
        "model": {
            "selected_model": MODEL_METADATA.get("selected_model"),
            "formula_version": MODEL_METADATA.get("formula_version"),
            "created_at_utc": MODEL_METADATA.get("created_at_utc"),
            "feature_count": len(Q_KEYS),
            "emotion_count": len(EMOTION_NAMES),
            "bundle_path": MODEL_METADATA.get("bundle_path"),
            "model_path": MODEL_METADATA.get("model_path"),
        },
        "metrics": {
            "overall_r2": metrics.get("overall_r2"),
            "overall_mae": metrics.get("overall_mae"),
            "strongest_emotions": strongest_emotions,
            "weakest_emotions": weakest_emotions,
        },
    }


@app.post("/chat")
def chat(msg: Message):
    ai_reply = get_ai_reply(msg.text, msg.history, msg.user_id)
    q_scores = normalize_q_scores(ai_reply.get("scores"))
    raw_emotions = predict_emotions([q_scores[key] for key in Q_KEYS])
    emotions = rebalance_emotions_from_analysis(raw_emotions, ai_reply.get("analysis", DEFAULT_ANALYSIS.copy()))
    smoothed_emotions = emotions.copy()
    trend = {
        "dominant_emotion": max(emotions, key=emotions.get),
        "direction": "steady",
        "delta": 0.0,
        "insight": "Emotion tracking started for this session.",
        "changes": [],
    }
    monthly_summary = {
        "dominant_emotion": max(emotions, key=emotions.get),
        "average_intensity": round(sum(emotions.values()) / len(emotions), 3),
        "message_count": 1,
        "summary": "Monthly insights will grow as more conversations are stored.",
    }

    db_error = None
    try:
        store_chat_event(msg.user_id, msg.text, ai_reply["reply"], q_scores, emotions, ai_reply.get("source", "unknown"))
        dashboard = build_dashboard(msg.user_id, emotions)
        smoothed_emotions = dashboard["smoothed_emotions"]
        trend = dashboard["trend"]
        monthly_summary = dashboard["monthly_summary"]
    except mysql.connector.Error as exc:
        db_error = str(exc)
        print(f"DB ERROR: {exc}")

    filtered_emotions = smoothed_emotions  # Already filtered by max() mostly, but let's just use smoothed for the UI
    display_emotions = amplify_emotions(filtered_emotions)
    top_emotions = sort_emotions(display_emotions, color_map=UI_EMOTION_COLORS)[:3]
    response = {
        "reply": {
            **ai_reply,
            "scores": q_scores,
        },
        "message": ai_reply["reply"],
        "ok": ai_reply.get("status") in {"success", "partial"},
        "dashboard": {
            "current_emotions": round_emotions(group_emotions(emotions)),
            "smoothed_emotions": round_emotions(smoothed_emotions),
            "display_emotions": round_emotions(display_emotions),
            "top_emotions": top_emotions,
            "trend": trend,
            "monthly_summary": monthly_summary,
            "emotion_colors": UI_EMOTION_COLORS,
            "chart_segments": build_chart_segments(display_emotions, keys=list(UI_EMOTION_MAP.keys()), color_map=UI_EMOTION_COLORS),
            "top_chart_segments": build_chart_segments(dict(sorted(display_emotions.items(), key=lambda item: item[1], reverse=True)[:5]), keys=list(UI_EMOTION_MAP.keys()), color_map=UI_EMOTION_COLORS),
        },
        "diagnostics": {
            "q_scores": q_scores,
            "analysis": ai_reply.get("analysis", DEFAULT_ANALYSIS.copy()),
            "raw_emotions": round_emotions(raw_emotions),
            "adjusted_emotions": round_emotions(emotions),
            "filtered_emotions": round_emotions(filtered_emotions),
            "source": ai_reply.get("source", "unknown"),
            "status": ai_reply.get("status", "unknown"),
            "model": {
                "selected_model": MODEL_METADATA.get("selected_model"),
                "formula_version": MODEL_METADATA.get("formula_version"),
                "overall_r2": MODEL_METADATA.get("metrics", {}).get("overall_r2"),
                "overall_mae": MODEL_METADATA.get("metrics", {}).get("overall_mae"),
            },
        },
    }
    if db_error:
        response["dashboard"]["db_error"] = db_error
    return response


def get_server_connection(with_database: bool = False):
    config = {
        "host": DB_HOST,
        "user": DB_USER,
        "password": DB_PASSWORD,
    }
    if with_database:
        config["database"] = DB_NAME
    return mysql.connector.connect(**config)


def ensure_database() -> None:
    server_conn = get_server_connection(with_database=False)
    server_cursor = server_conn.cursor()
    server_cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
    server_cursor.close()
    server_conn.close()

    conn = get_server_connection(with_database=True)
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS messages (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            sender VARCHAR(20) NOT NULL,
            message_text TEXT NOT NULL,
            source VARCHAR(120) NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    emotion_columns_sql = ",\n".join([f"{emotion} FLOAT NOT NULL" for emotion in EMOTION_NAMES])
    cursor.execute(
        f"""
        CREATE TABLE IF NOT EXISTS emotion_history (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            dominant_emotion VARCHAR(50) NOT NULL,
            q_scores_json JSON NOT NULL,
            source VARCHAR(120) NULL,
            {emotion_columns_sql},
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()
    cursor.close()
    conn.close()


def store_chat_event(user_id: int, user_text: str, bot_text: str, q_scores: dict[str, float], emotions: dict[str, float], source: str) -> None:
    conn = get_server_connection(with_database=True)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO messages (user_id, sender, message_text) VALUES (%s, %s, %s)",
        (user_id, "user", user_text),
    )
    cursor.execute(
        "INSERT INTO messages (user_id, sender, message_text) VALUES (%s, %s, %s)",
        (user_id, "bot", bot_text),
    )
    dominant_emotion = max(emotions, key=emotions.get)
    emotion_fields = ", ".join(EMOTION_NAMES)
    placeholders = ", ".join(["%s"] * len(EMOTION_NAMES))
    cursor.execute(
        f"""
        INSERT INTO emotion_history (
            user_id, dominant_emotion, q_scores_json, {emotion_fields}
        ) VALUES (%s, %s, %s, {placeholders})
        """,
        (
            user_id,
            dominant_emotion,
            json.dumps(q_scores),
            *[float(emotions[name]) for name in EMOTION_NAMES],
        ),
    )
    conn.commit()
    cursor.close()
    conn.close()


def fetch_recent_emotions(user_id: int, limit: int = 6) -> list[dict[str, Any]]:
    conn = get_server_connection(with_database=True)
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        f"""
        SELECT dominant_emotion, created_at, {', '.join(EMOTION_NAMES)}
        FROM emotion_history
        WHERE user_id = %s
        ORDER BY created_at DESC, id DESC
        LIMIT %s
        """,
        (user_id, limit),
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return list(reversed(rows))


def fetch_recent_messages(user_id: int, limit: int = 8) -> list[dict[str, Any]]:
    conn = get_server_connection(with_database=True)
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        """
        SELECT sender, message_text
        FROM messages
        WHERE user_id = %s
        ORDER BY created_at DESC, id DESC
        LIMIT %s
        """,
        (user_id, limit),
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return list(reversed(rows))


def fetch_monthly_emotions(user_id: int) -> list[dict[str, Any]]:
    conn = get_server_connection(with_database=True)
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        f"""
        SELECT dominant_emotion, created_at, {', '.join(EMOTION_NAMES)}
        FROM emotion_history
        WHERE user_id = %s
          AND YEAR(created_at) = YEAR(CURRENT_DATE())
          AND MONTH(created_at) = MONTH(CURRENT_DATE())
        ORDER BY created_at ASC, id ASC
        """,
        (user_id,),
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows


def round_emotions(emotions: dict[str, float]) -> dict[str, float]:
    return {key: round(float(value), 4) for key, value in emotions.items()}


def sort_emotions(emotions: dict[str, float], color_map: dict = None) -> list[dict[str, Any]]:
    if color_map is None: color_map = EMOTION_COLORS
    return [
        {
            "name": name,
            "value": round(float(value), 4),
            "color": color_map.get(name, "#94a3b8"),
        }
        for name, value in sorted(emotions.items(), key=lambda item: item[1], reverse=True)
    ]


def average_emotions(rows: list[dict[str, Any]], keys: list[str] = None) -> dict[str, float]:
    if keys is None: keys = EMOTION_NAMES
    if not rows:
        return {emotion: 0.0 for emotion in keys}

    return {
        emotion: sum(float(row.get(emotion, 0.0)) for row in rows) / len(rows)
        for emotion in keys
    }


def blend_emotions(previous: dict[str, float], current: dict[str, float], old_weight: float = 0.7, new_weight: float = 0.3, keys: list[str] = None) -> dict[str, float]:
    if keys is None: keys = EMOTION_NAMES
    return {
        emotion: (old_weight * float(previous.get(emotion, 0.0))) + (new_weight * float(current.get(emotion, 0.0)))
        for emotion in keys
    }


def amplify_emotions(emotions: dict[str, float]) -> dict[str, float]:
    if not emotions:
        return {}

    minimum = min(emotions.values())
    adjusted = {emotion: max(float(value) - minimum, 0.01) for emotion, value in emotions.items()}
    total = sum(adjusted.values())
    normalized = {emotion: value / total for emotion, value in adjusted.items()}
    sharpened = {emotion: value ** 0.72 for emotion, value in normalized.items()}
    sharpened_total = sum(sharpened.values())
    return {emotion: value / sharpened_total for emotion, value in sharpened.items()}


def filter_emotion_noise(emotions: dict[str, float]) -> dict[str, float]:
    if not emotions:
        return {}

    ordered = sorted(emotions.items(), key=lambda item: item[1], reverse=True)
    dominant_emotion, dominant_value = ordered[0]
    dominant_band = EMOTION_CALIBRATION.get(dominant_emotion, {})
    filtered: dict[str, float] = {}

    for emotion, value in emotions.items():
        numeric = float(value)
        calibration = EMOTION_CALIBRATION.get(emotion, {})
        mean = float(calibration.get("mean", 0.0))
        p50 = float(calibration.get("p50", mean))
        p75 = float(calibration.get("p75", p50))
        p90 = float(calibration.get("p90", p75))
        std = float(calibration.get("std", 0.0))

        adaptive_floor = max(0.04, mean + (0.15 * std))
        relative_floor = max(adaptive_floor, min(p75, dominant_value * 0.52))
        standout_floor = max(p90, mean + std)
        keep = False

        if emotion == dominant_emotion:
            keep = True
        elif numeric >= standout_floor:
            keep = True
        elif numeric >= relative_floor:
            keep = True
        elif numeric >= p50 and numeric >= dominant_value * 0.7:
            keep = True

        if dominant_emotion in POSITIVE_EMOTIONS and emotion in NEGATIVE_EMOTIONS and numeric < max(p75, dominant_value * 0.48):
            keep = False

        if dominant_emotion in NEGATIVE_EMOTIONS and emotion in POSITIVE_EMOTIONS and numeric < max(p75, dominant_value * 0.48):
            keep = False

        if dominant_value >= float(dominant_band.get("p90", dominant_value)) and numeric < max(p75, dominant_value * 0.42):
            keep = False

        filtered[emotion] = numeric if keep else 0.0

    if sum(1 for value in filtered.values() if value > 0) < 3:
        for emotion, value in ordered[:3]:
            filtered[emotion] = float(value)

    return filtered


def describe_trend(delta: float) -> str:
    if delta > 0.05:
        return "up"
    if delta < -0.05:
        return "down"
    return "steady"


def build_trend(current: dict[str, float], previous_average: dict[str, float], keys: list[str] = None, color_map: dict = None) -> dict[str, Any]:
    if keys is None: keys = EMOTION_NAMES
    if color_map is None: color_map = EMOTION_COLORS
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
    main_change = changes[0]
    if main_change["direction"] == "up":
        insight = f"{main_change['emotion'].title()} is increasing across your recent messages."
    elif main_change["direction"] == "down":
        insight = f"{main_change['emotion'].title()} is easing compared with your recent messages."
    else:
        insight = f"{main_change['emotion'].title()} is staying fairly steady right now."

    return {
        "dominant_emotion": max(current, key=current.get),
        "direction": main_change["direction"],
        "delta": main_change["delta"],
        "insight": insight,
        "changes": changes[:5],
    }


def build_monthly_summary(rows: list[dict[str, Any]], keys: list[str] = None) -> dict[str, Any]:
    if keys is None: keys = EMOTION_NAMES
    if not rows:
        return {
            "dominant_emotion": "none",
            "average_intensity": 0.0,
            "message_count": 0,
            "summary": "Monthly insights will appear after emotion history is stored.",
        }

    averages = average_emotions(rows, keys)
    dominant_emotion = max(averages, key=averages.get)
    average_intensity = sum(averages.values()) / len(averages)
    return {
        "dominant_emotion": dominant_emotion,
        "average_intensity": round(average_intensity, 4),
        "message_count": len(rows),
        "summary": f"This month {dominant_emotion} has been the strongest overall pattern in the tracked conversations.",
    }


def build_chart_segments(emotions: dict[str, float], keys: list[str] = None, color_map: dict = None) -> list[dict[str, Any]]:
    if keys is None: keys = EMOTION_NAMES
    if color_map is None: color_map = EMOTION_COLORS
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

    # Group historical rows
    for r in recent_rows: r.update(group_emotions(r))
    for r in monthly_rows: r.update(group_emotions(r))
    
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
            "insight": "Emotion tracking started for this session.",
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


def rebalance_emotions_from_analysis(emotions: dict[str, float], analysis: dict[str, Any]) -> dict[str, float]:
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
            adjusted[emotion] *= factor

    if {"nervous", "anxious", "anxiety", "fear", "stress", "stressed"} & analysis_emotions:
        adjusted["excitement"] *= 0.1
        adjusted["anxiety"] = min(1.0, adjusted["anxiety"] * 1.12)
        adjusted["stress"] = min(1.0, adjusted["stress"] * 1.08)
        adjusted["fear"] = min(1.0, adjusted["fear"] * 1.08)

    if positive_hits and not negative_hits:
        for emotion, factor in {
            "fear": 0.6,
            "guilt": 0.55,
            "shame": 0.55,
            "anger": 0.7,
            "frustration": 0.72,
        }.items():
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


def normalize_reply_payload(payload: Any, *, source: str, status: str = "success") -> dict[str, Any]:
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


def clean_reply_text(text: str) -> str:
    cleaned = " ".join(str(text).strip().split())
    cleaned = re.sub(r"\s+([,.!?;:])", r"\1", cleaned)
    cleaned = cleaned.strip(" \t\r\n\"'")

    if not cleaned:
        return ""

    if cleaned[-1].isalnum():
        cleaned = f"{cleaned}..."

    return cleaned


def looks_incomplete_reply(text: str) -> bool:
    cleaned = str(text).strip()
    if not cleaned:
        return True

    lowered = cleaned.lower()
    incomplete_endings = (
        " and",
        " or",
        " but",
        " because",
        " so",
        " if",
        " when",
        " that",
        " which",
        " with",
        " about",
        " for",
        " to",
        " of",
        " in",
        " on",
        " at",
        " it",
        " it's",
        " its",
        " this",
        " totally",
        " really",
        " very",
    )

    if cleaned.endswith("..."):
        return True

    if cleaned[-1] not in ".!?":
        return True

    return any(lowered.endswith(ending) for ending in incomplete_endings)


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


def build_contents(history: list[ChatTurn], latest_text: str, stored_messages: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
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
    except mysql.connector.Error as exc:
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
