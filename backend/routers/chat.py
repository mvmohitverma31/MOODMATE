from fastapi import APIRouter
import mysql.connector

from database import fetch_recent_messages, store_chat_event
from models import Message
from prompts import (
    DEFAULT_ANALYSIS,
    Q_KEYS,
    UI_EMOTION_COLORS,
    UI_EMOTION_MAP,
)
from services.chat_service import (
    amplify_emotions,
    build_chart_segments,
    build_dashboard,
    get_ai_reply,
    group_emotions,
    normalize_q_scores,
    rebalance_emotions_from_analysis,
    round_emotions,
    sort_emotions,
)
from services.emotion_services import (
    MODEL_METADATA,
    predict_emotions,
)

router = APIRouter(prefix="", tags=["chat"])


@router.get("/chat/{user_id}")
def get_chat_history(user_id: int, limit: int = 50):
    try:
        messages = fetch_recent_messages(user_id, limit=max(1, min(limit, 200)))
        return {
            "status": "success",
            "messages": [
                {"sender": item["sender"], "text": item["message_text"]}
                for item in messages
            ],
        }
    except Exception as exc:
        print(f"CHAT HISTORY ERROR: {exc}")
        return {"status": "error", "messages": [], "error": str(exc)}


@router.post("/chat")
def chat_endpoint(msg: Message):
    ai_reply = get_ai_reply(msg.text, msg.history, msg.user_id)
    q_scores = normalize_q_scores(ai_reply.get("scores"))
    raw_emotions = predict_emotions([q_scores[key] for key in Q_KEYS])
    emotions = rebalance_emotions_from_analysis(
        raw_emotions, ai_reply.get("analysis", DEFAULT_ANALYSIS.copy())
    )
    smoothed_emotions = emotions.copy()
    trend = {
        "dominant_emotion": max(emotions, key=emotions.get),
        "direction": "steady",
        "delta": 0.0,
        "insight": "Emotion tracking initiated for this check-in.",
        "changes": [],
    }
    monthly_summary = {
        "dominant_emotion": max(emotions, key=emotions.get),
        "average_intensity": round(sum(emotions.values()) / len(emotions), 3),
        "message_count": 1,
        "summary": "Monthly emotional patterns will aggregate as you continue conversations.",
    }

    db_error = None
    try:
        store_chat_event(
            msg.user_id,
            msg.text,
            ai_reply["reply"],
            q_scores,
            emotions,
            ai_reply.get("source", "unknown"),
        )
        dashboard = build_dashboard(msg.user_id, emotions)
        smoothed_emotions = dashboard["smoothed_emotions"]
        trend = dashboard["trend"]
        monthly_summary = dashboard["monthly_summary"]
    except mysql.connector.Error as exc:
        db_error = str(exc)
        print(f"DB ERROR: {exc}")
    except Exception as exc:
        db_error = str(exc)
        print(f"STORAGE ERROR: {exc}")

    filtered_emotions = smoothed_emotions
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
            "chart_segments": build_chart_segments(
                display_emotions,
                keys=list(UI_EMOTION_MAP.keys()),
                color_map=UI_EMOTION_COLORS,
            ),
            "top_chart_segments": build_chart_segments(
                dict(
                    sorted(display_emotions.items(), key=lambda item: item[1], reverse=True)[:5]
                ),
                keys=list(UI_EMOTION_MAP.keys()),
                color_map=UI_EMOTION_COLORS,
            ),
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
