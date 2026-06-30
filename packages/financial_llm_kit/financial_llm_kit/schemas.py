from pydantic import BaseModel, Field


class ReportSummary(BaseModel):
    one_sentence: str = ""
    investment_thesis: list[str] = Field(default_factory=list)
    rating: str = "unknown"
    target_price: str = "unknown"
    key_data: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    companies: list[str] = Field(default_factory=list)
    industries: list[str] = Field(default_factory=list)
    region: str = "unknown"
