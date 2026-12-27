from fastapi import APIRouter, Depends, Path

from .schemas import StudentCreate, UserCreate, UserFilterQuery, UserListResponse, UserResponse, UserUpdate
from app.modules.identity.auth.dependencies import require_roles
from app.modules.identity.http import IdentityRoute
from app.modules.identity.manage_user import service


users_router = APIRouter(prefix="/users", tags=["Users (legacy)"],
                         dependencies=[Depends(require_roles("Manager"))], route_class=IdentityRoute)


manager_router = APIRouter(prefix="/manager/users", tags=["Manager users"],
                           dependencies=[Depends(require_roles("Manager"))], route_class=IdentityRoute)


@manager_router.get("", response_model=UserListResponse, summary="Search accounts by name, email or code")
def list_users(filters: UserFilterQuery = Depends()):
    return service.list_users(filters)


@users_router.get("", response_model=list[UserResponse], deprecated=True)
def legacy_list_users(filters: UserFilterQuery = Depends()):
    return service.list_users(filters)["items"]


@users_router.get("/{user_id}", response_model=UserResponse, deprecated=True)
@manager_router.get("/{user_id}", response_model=UserResponse, summary="Read account with profile and department")
def get_user(user_id: int = Path(gt=0)):
    return service.get_current_user(user_id)


@users_router.post("", response_model=UserResponse, status_code=201, deprecated=True)
@manager_router.post("", response_model=UserResponse, status_code=201, summary="Create account and profile atomically")
def create_user(payload: StudentCreate | UserCreate):
    return service.create_user(payload)


@users_router.patch("/{user_id}", response_model=UserResponse, deprecated=True)
@manager_router.patch("/{user_id}", response_model=UserResponse, summary="Update account and matching role profile atomically")
def update_user(payload: UserUpdate, user_id: int = Path(gt=0)):
    return service.update_user(user_id, payload.model_dump(exclude_unset=True))
