from __future__ import annotations

from fastapi import HTTPException, status

from app.core.enums import Role
from app.db.entities import User
from app.repositories.repository import Repository
from app.schemas.stats import AdminStatsResponse, OwnerStatsResponse

class StatsService:
    def __init__(self, repository: Repository) -> None:
        self.repository = repository

    def get_owner_stats(self, *, user: User) -> OwnerStatsResponse:
        if user.role != Role.MULTIPLEX_OWNER:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only multiplex owners can access owner stats")
            
        stats = self.repository.get_owner_stats(user.id)
        return OwnerStatsResponse(
            total_bookings=stats["total_bookings"],
            total_revenue_cents=stats["total_revenue_cents"],
            top_shows=[
                {"show_id": ts["show_id"], "title": ts["title"], "tickets_sold": ts["tickets_sold"]}
                for ts in stats["top_shows"]
            ]
        )

    def get_admin_stats(self, *, user: User) -> AdminStatsResponse:
        if user.role != Role.ADMIN:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admins can access platform stats")
            
        stats = self.repository.get_admin_stats()
        return AdminStatsResponse(
            total_end_users=stats["total_end_users"],
            total_active_owners=stats["total_active_owners"],
            total_platform_bookings=stats["total_platform_bookings"],
            total_platform_revenue_cents=stats["total_platform_revenue_cents"],
            top_performing_shows=[
                {"show_id": ts["show_id"], "title": ts["title"], "tickets_sold": ts["tickets_sold"]}
                for ts in stats["top_performing_shows"]
            ]
        )
