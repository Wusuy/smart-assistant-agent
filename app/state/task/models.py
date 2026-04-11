from pydantic import BaseModel, Field


class TaskState(BaseModel):
    task_type: str = "knowledge_consultation"
    task_stage: str = "understanding"
    slots: dict = Field(default_factory=dict)
    recent_results: list[dict] = Field(default_factory=list)
