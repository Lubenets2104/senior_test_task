from pydantic import BaseModel


class StatusSummary(BaseModel):
    """Summary for a single status."""
    
    count: int
    total_amount: float


class DealsSummaryResponse(BaseModel):
    """Deals summary response."""
    
    by_status: dict[str, StatusSummary]
    won_avg_amount: float
    new_deals_last_30_days: int


class FunnelStage(BaseModel):
    """Funnel stage data."""
    
    stage: str
    count: int
    conversion_to_next: float | None


class DealsFunnelResponse(BaseModel):
    """Deals funnel response."""
    
    stages: list[FunnelStage]
