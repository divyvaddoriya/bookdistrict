from __future__ import annotations

from fastapi import HTTPException, status

from app.core.enums import ApprovalStatus, Role
from app.core.security import utc_now
from app.repositories.repository import Repository
from app.schemas.auth import UserResponse


class AdminService:
    def __init__(self, repository: Repository) -> None:
        self.repository = repository

    def list_pending_users(self) -> list[UserResponse]:
        return [
            UserResponse(
                id=user.id,
                identifier=user.identifier,
                full_name=user.full_name,
                role=user.role,
                approval_status=user.approval_status,
                created_at=user.created_at,
            )
            for user in self.repository.list_pending_approvals()
        ]

    def update_approval(self, *, user_id: str, status_value: ApprovalStatus) -> UserResponse:
        user = self.repository.get_user_by_id(user_id)
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        if user.role not in {Role.HOST, Role.MULTIPLEX_OWNER}:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only hosts and multiplex owners require approval",
            )

        updated_user = self.repository.update_user_approval_status(
            user_id=user_id,
            approval_status=status_value,
            now=utc_now(),
        )
        if updated_user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        return UserResponse(
            id=updated_user.id,
            identifier=updated_user.identifier,
            full_name=updated_user.full_name,
            role=updated_user.role,
            approval_status=updated_user.approval_status,
            created_at=updated_user.created_at,
        )
