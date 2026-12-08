from pydantic import BaseModel, Field


class GenerateReportRequest(BaseModel):
    report_type: str = Field(
        ...,
        pattern="^(profiling|quality|imbalance|fairness|diagnostics|optimization|comparison)$",
    )
    report_format: str = Field(..., pattern="^(pdf|csv|xlsx|json)$")
    version_id: str | None = None
    title: str | None = Field(default=None, max_length=255)


class AssistantExplainRequest(BaseModel):
    focus_area: str = Field(
        default="overall",
        pattern="^(overall|quality|imbalance|fairness|diagnostics|optimization|comparison)$",
    )
    question: str | None = Field(default=None, max_length=1000)
    version_id: str | None = None
