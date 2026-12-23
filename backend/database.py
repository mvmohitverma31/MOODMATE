import json
import os
from pathlib import Path
from typing import Any

import mysql.connector
from services.emotion_services import EMOTION_NAMES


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

DB_HOST = os.getenv("MYSQL_HOST", "localhost")
DB_USER = os.getenv("MYSQL_USER", "root")
DB_PASSWORD = os.getenv("MYSQL_PASSWORD", "mannu")
DB_DATABASE = os.getenv("MYSQL_DATABASE", "emotion_app")


def get_server_connection(with_database: bool = False):
    config = {
        "host": DB_HOST,
        "user": DB_USER,
        "password": DB_PASSWORD,
        "connection_timeout": 5,
    }
    if with_database:
        config["database"] = DB_DATABASE
    return mysql.connector.connect(**config)


def ensure_database() -> None:
    server_conn = get_server_connection(with_database=False)
    server_cursor = server_conn.cursor()
    server_cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_DATABASE}`")
    server_cursor.close()
    server_conn.close()

    conn = get_server_connection(with_database=True)
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            user_id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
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
    emotion_columns_sql = ",\n".join([f"`{emotion}` FLOAT NOT NULL" for emotion in EMOTION_NAMES])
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

    # Keep older local databases compatible with the current persistence model.
    for table, column, definition in (
        ("messages", "source", "VARCHAR(120) NULL"),
        ("messages", "created_at", "TIMESTAMP DEFAULT CURRENT_TIMESTAMP"),
        ("emotion_history", "source", "VARCHAR(120) NULL"),
        ("emotion_history", "created_at", "TIMESTAMP DEFAULT CURRENT_TIMESTAMP"),
    ):
        cursor.execute(f"SHOW COLUMNS FROM `{table}` LIKE %s", (column,))
        if cursor.fetchone() is None:
            cursor.execute(f"ALTER TABLE `{table}` ADD COLUMN `{column}` {definition}")

    conn.commit()
    cursor.close()
    conn.close()


def store_chat_event(
    user_id: int,
    user_text: str,
    bot_text: str,
    q_scores: dict[str, float],
    emotions: dict[str, float],
    source: str,
) -> None:
    conn = get_server_connection(with_database=True)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO messages (user_id, sender, message_text, source) VALUES (%s, %s, %s, %s)",
        (user_id, "user", user_text, source),
    )
    cursor.execute(
        "INSERT INTO messages (user_id, sender, message_text, source) VALUES (%s, %s, %s, %s)",
        (user_id, "bot", bot_text, source),
    )
    dominant_emotion = max(emotions, key=emotions.get)
    emotion_fields = ", ".join([f"`{name}`" for name in EMOTION_NAMES])
    placeholders = ", ".join(["%s"] * len(EMOTION_NAMES))
    cursor.execute(
        f"""
        INSERT INTO emotion_history (
            user_id, dominant_emotion, q_scores_json, source, {emotion_fields}
        ) VALUES (%s, %s, %s, %s, {placeholders})
        """,
        (
            user_id,
            dominant_emotion,
            json.dumps(q_scores),
            source,
            *[float(emotions[name]) for name in EMOTION_NAMES],
        ),
    )
    conn.commit()
    cursor.close()
    conn.close()


def fetch_recent_emotions(user_id: int, limit: int = 6) -> list[dict[str, Any]]:
    conn = get_server_connection(with_database=True)
    cursor = conn.cursor(dictionary=True)
    emotion_cols = ", ".join([f"`{name}`" for name in EMOTION_NAMES])
    cursor.execute(
        f"""
        SELECT dominant_emotion, created_at, {emotion_cols}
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
        ORDER BY created_at DESC, message_id DESC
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
    emotion_cols = ", ".join([f"`{name}`" for name in EMOTION_NAMES])
    cursor.execute(
        f"""
        SELECT dominant_emotion, created_at, {emotion_cols}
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
