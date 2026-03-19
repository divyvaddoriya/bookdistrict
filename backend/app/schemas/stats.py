from __future__ import annotations

from pydantic import BaseModel

class ShowStats(BaseModel):
    show_id: str
    title: str
    tickets_sold: int

class OwnerStatsResponse(BaseModel):
    total_bookings: int
    total_revenue_cents: int
    top_shows: list[ShowStats]

class AdminStatsResponse(BaseModel):
    total_end_users: int
    total_active_owners: int
    total_platform_bookings: int
    total_platform_revenue_cents: int
    top_performing_shows: list[ShowStats]
