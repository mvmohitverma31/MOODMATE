from typing import Optional
from pydantic import BaseModel, Field


class ChatTurn(BaseModel):
    role: str
    text: str


class Message(BaseModel):
    text: str
    user_id: int = 1
    history: list[ChatTurn] = Field(default_factory=list)


class UserLogin(BaseModel):
    name: str


class DiagnosticsResponse(BaseModel):
    status: str
    model: dict
    metrics: dict
