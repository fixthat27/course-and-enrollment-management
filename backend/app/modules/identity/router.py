from fastapi import APIRouter, HTTPException, status

from app.core.exceptions import AuthError
from app.core.security import create_access_token
from app.modules.identity import service
from app.modules.identity.schemas import (
    LoginRequest,
    Token,
    UserCreate,
    UserResponse,
    UserUpdate,
)

auth_router = APIRouter(prefix="/auth", tags=["Auth"])
users_router = APIRouter(prefix="/users", tags=["Users"])


# --- Auth Endpoints ---

@auth_router.post("/login", response_model=Token)
def login(payload: LoginRequest):
    try:
        service.authenticate_user(payload.email, payload.password)
    except AuthError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=exc.message,
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user = service.get_current_user_by_email(payload.email)
    access_token = create_access_token(subject=user["id"])
    return {"access_token": access_token, "token_type": "bearer"}


# --- Users Endpoints ---

@users_router.get("", response_model=list[UserResponse])
def get_users():
    return service.list_users()


@users_router.get("/{user_id}", response_model=UserResponse)
def get_user(user_id: int):
    user = service.find_user(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return user


@users_router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_user(payload: UserCreate):
    try:
        return service.create_user(payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@users_router.patch("/{user_id}", response_model=UserResponse)
def update_user(user_id: int, payload: UserUpdate):
    try:
        user = service.update_user(
            user_id,
            payload.model_dump(exclude_unset=True),
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return user


# Combined router for the entire identity module
router = APIRouter()
router.include_router(auth_router)
router.include_router(users_router)
