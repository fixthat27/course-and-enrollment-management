from fastapi import APIRouter, HTTPException, status

from app.core.security import create_access_token
from app.core.exceptions import AuthError
from app.schemas.auth import LoginRequest, Token
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/login", response_model=Token)
def login(payload: LoginRequest):
    try:
        auth_service.authenticate_user(payload.email, payload.password)
    except AuthError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=exc.message,
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user = auth_service.get_current_user_by_email(payload.email)
    access_token = create_access_token(subject=user["id"])
    return {"access_token": access_token}
