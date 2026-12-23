from fastapi import APIRouter
from database import (
    fetch_monthly_emotions,
    get_server_connection,
)
from prompts import UI_EMOTION_COLORS, UI_EMOTION_MAP
from services.chat_service import (
    average_emotions,
    build_monthly_summary,
    group_emotions,
)
from services.emotion_services import EMOTION_NAMES

router = APIRouter(prefix="", tags=["dashboard"])


@router.get("/insights/{user_id}")
def get_insights(user_id: int):
    try:
        monthly_rows = fetch_monthly_emotions(user_id)
        ui_keys = list(UI_EMOTION_MAP.keys())

        chart_data = []
        for row in monthly_rows:
            grouped = group_emotions(row)
            item = {
                "created_at": row["created_at"].isoformat()
                if hasattr(row["created_at"], "isoformat")
                else str(row["created_at"])
            }
            item.update(grouped)
            chart_data.append(item)

        summary = build_monthly_summary(monthly_rows, keys=ui_keys)
        grouped_rows = [{**row, **group_emotions(row)} for row in monthly_rows]
        overall_averages = average_emotions(grouped_rows, ui_keys)
        top_emotions = [
            {
                "name": k,
                "value": round(v, 4),
                "color": UI_EMOTION_COLORS.get(k, "#94a3b8"),
            }
            for k, v in sorted(overall_averages.items(), key=lambda item: item[1], reverse=True)[:5]
        ]

        return {
            "status": "success",
            "trend_data": chart_data,
            "monthly_summary": summary,
            "top_emotions": top_emotions,
            "emotion_colors": UI_EMOTION_COLORS,
        }
    except Exception as exc:
        print(f"INSIGHTS ERROR: {exc}")
        return {"status": "error", "error": str(exc)}


@router.get("/journey/{user_id}")
def get_journey_calendar(user_id: int):
    try:
        conn = get_server_connection(with_database=True)
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT DATE(created_at) as log_date, dominant_emotion
            FROM emotion_history
            WHERE user_id = %s
              AND YEAR(created_at) = YEAR(CURRENT_DATE())
              AND MONTH(created_at) = MONTH(CURRENT_DATE())
            ORDER BY created_at ASC
            """,
            (user_id,),
        )
        rows = cursor.fetchall()
        cursor.close()
        conn.close()

        daily_summary = {}
        for row in rows:
            date_str = str(row["log_date"])
            daily_summary[date_str] = row["dominant_emotion"]

        return {
            "status": "success",
            "calendar_data": daily_summary,
            "emotion_colors": UI_EMOTION_COLORS,
        }
    except Exception as exc:
        print(f"JOURNEY CALENDAR ERROR: {exc}")
        return {"status": "error", "error": str(exc)}


@router.get("/journey/{user_id}/{date_str}")
def get_journey_day(user_id: int, date_str: str):
    try:
        conn = get_server_connection(with_database=True)
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT sender, message_text, created_at
            FROM messages
            WHERE user_id = %s
              AND DATE(created_at) = %s
            ORDER BY created_at ASC
            """,
            (user_id, date_str),
        )
        messages = cursor.fetchall()

        for msg in messages:
            if hasattr(msg["created_at"], "isoformat"):
                msg["created_at"] = msg["created_at"].isoformat()
            else:
                msg["created_at"] = str(msg["created_at"])

        emotion_cols = ", ".join([f"`{name}`" for name in EMOTION_NAMES])
        cursor.execute(
            f"""
            SELECT dominant_emotion, {emotion_cols}
            FROM emotion_history
            WHERE user_id = %s
              AND DATE(created_at) = %s
            ORDER BY created_at DESC
            LIMIT 1
            """,
            (user_id, date_str),
        )
        emotion_row = cursor.fetchone()

        cursor.close()
        conn.close()

        return {
            "status": "success",
            "messages": messages,
            "emotions": emotion_row if emotion_row else None,
        }
    except Exception as exc:
        print(f"JOURNEY DAY ERROR: {exc}")
        return {"status": "error", "error": str(exc)}
