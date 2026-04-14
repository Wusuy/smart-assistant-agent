from pydantic import BaseModel, Field


class TaskState(BaseModel):
    task_type: str = "knowledge_consultation"
    task_stage: str = "understanding"
    # 当前任务的结构化上下文参数（如 scenic_name/date/ticket_type）。
    slots: dict = Field(default_factory=dict)
    # 最近几次 Agent 执行结果摘要，不存原始接口大响应。
    recent_results: list[dict] = Field(default_factory=list)
