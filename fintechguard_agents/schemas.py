
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AgentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=5000)
    conversation_id: int | None = Field(default=None, gt=0)
    ticket_id: int | None = Field(default=None, gt=0)

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("A mensagem não pode estar vazia.")

        return value


class AgentResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conversation_id: int
    intent: str

    risk_level: Literal[
        "low",
        "medium",
        "high",
        "critical",
    ]

    requires_human: bool

    action: Literal[
        "automated_assistance",
        "human_escalation",
        "emergency_escalation",
    ]

    priority: Literal[
        "normal",
        "medium",
        "high",
        "urgent",
    ]

    response: str
    navigation_url: str | None = None
    platform_action: str | None = None
    suggestions: list[str] = Field(default_factory=list)
    ticket_id: int | None = Field(default=None, gt=0)
