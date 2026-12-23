from contextlib import asynccontextmanager
from threading import Thread
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import ensure_database, load_local_env
from routers.auth import router as auth_router
from routers.chat import router as chat_router
from routers.dashboard import router as dashboard_router
from routers.diagnostics import router as diagnostics_router

load_local_env()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Thread(target=_initialize_database, daemon=True).start()
    yield


def _initialize_database() -> None:
    try:
        ensure_database()
    except Exception as exc:
        print(f"Database initialization warning: {exc}")


app = FastAPI(
    title="MoodMate API",
    description="Backend API for MoodMate emotion tracking and conversational companion.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(dashboard_router)
app.include_router(diagnostics_router)


@app.get("/")
def root():
    return {"name": "MoodMate API", "status": "online", "version": "1.0.0"}


@app.get("/health")
def health():
    return {"status": "healthy"}
