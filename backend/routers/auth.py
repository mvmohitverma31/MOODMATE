from fastapi import APIRouter
import mysql.connector

from database import get_server_connection
from models import UserLogin

router = APIRouter(prefix="", tags=["auth"])


@router.post("/login")
def login(user: UserLogin):
    try:
        conn = get_server_connection(with_database=True)
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT user_id, name FROM users WHERE name = %s", (user.name,))
        row = cursor.fetchone()

        if row:
            user_id = row["user_id"]
            name = row["name"]
        else:
            cursor.execute("INSERT INTO users (name) VALUES (%s)", (user.name,))
            conn.commit()
            user_id = cursor.lastrowid
            name = user.name

        cursor.close()
        conn.close()
        return {"user_id": user_id, "name": name, "status": "success"}
    except mysql.connector.Error as exc:
        print(f"DB LOGIN ERROR: {exc}")
        return {"error": str(exc), "status": "error"}
    except Exception as exc:
        print(f"LOGIN ERROR: {exc}")
        return {"error": str(exc), "status": "error"}
