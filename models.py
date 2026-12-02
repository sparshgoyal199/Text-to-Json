from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


class AnalyzeRequest(BaseModel):
    text: str = Field(..., min_length=1, description="Unstructured text to convert into structured JSON.")
    timeout_seconds: Optional[float] = Field(
        default=None,
        gt=0,
        le=60,
        description="Optional per-request timeout in seconds.",
    )


class ActionItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task: str = Field(description="Actionable follow-up task.")
    owner: str = Field(description="Responsible person or team, or 'Unassigned'.")
    priority: Literal["low", "medium", "high"] = Field(description="Priority level.")


class StructuredAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(description="Short headline summarizing the text.")
    category: Literal["bug_report", "feature_request", "meeting_notes", "support_ticket", "other"] = Field(
        description="Category of the input text."
    )
    sentiment: Literal["positive", "neutral", "negative", "mixed"] = Field(
        description="Overall tone of the text."
    )
    summary: str = Field(description="Concise 1-2 sentence summary.")
    key_points: list[str] = Field(description="Key takeaways from the text.")
    action_items: list[ActionItem] = Field(description="Follow-up tasks extracted from the text.")
