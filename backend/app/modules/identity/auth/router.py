from fastapi import APIRouter, Depends

from .schemas import LoginRequest, Token
from app.modules.identity.auth import service
from app.modules.identity.auth.dependencies import get_current_user
from app.modules.identity.http import IdentityRoute
from app.modules.identity.manage_user.schemas import UserResponse


auth_router = APIRouter(prefix="/auth", tags=["Auth"], route_class=IdentityRoute)


@auth_router.post("/login", response_model=Token, summary="Authenticate an active account")
def login(payload: LoginRequest):
    return service.login(payload.email, payload.password)


@auth_router.get("/me", response_model=UserResponse, summary="Read own account and role profile")
def me(user: dict = Depends(get_current_user)):
    return user
