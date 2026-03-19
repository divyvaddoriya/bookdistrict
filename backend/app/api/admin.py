from fastapi import APIRouter, Depends

from app.api.deps import authorize, get_admin_service
from app.core.enums import ApprovalStatus, Role
from app.db.entities import User
from app.schemas.admin import ApprovalDecisionRequest, PendingUsersResponse
from app.schemas.auth import UserResponse
from app.services.admin_service import AdminService


router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/pending-users", response_model=PendingUsersResponse)
def pending_users(
    _: User = Depends(authorize(Role.ADMIN)),
    admin_service: AdminService = Depends(get_admin_service),
) -> PendingUsersResponse:
    return PendingUsersResponse(users=admin_service.list_pending_users())


@router.post("/approve-user", response_model=UserResponse)
def approve_user(
    payload: ApprovalDecisionRequest,
    _: User = Depends(authorize(Role.ADMIN)),
    admin_service: AdminService = Depends(get_admin_service),
) -> UserResponse:
    return admin_service.update_approval(user_id=payload.user_id, status_value=ApprovalStatus.APPROVED)


@router.post("/reject-user", response_model=UserResponse)
def reject_user(
    payload: ApprovalDecisionRequest,
    _: User = Depends(authorize(Role.ADMIN)),
    admin_service: AdminService = Depends(get_admin_service),
) -> UserResponse:
    return admin_service.update_approval(user_id=payload.user_id, status_value=ApprovalStatus.REJECTED)
