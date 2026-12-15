
from pydantic import BaseModel, Field
from typing import Literal


class SuggestedTask(BaseModel):

    title: str = Field(
        description="Short title of the task"
    )

    description: str = Field(
        description="Detailed explanation of the task"
    )

    priority: Literal["low", "medium", "high"]


class TaskSuggestionResponse(BaseModel):

    tasks: list[SuggestedTask]
