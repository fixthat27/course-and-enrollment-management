"""HTTP adapters for authentication and Manager account management."""
from fastapi import APIRouter, Depends, Path
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from fastapi.responses import JSONResponse
from app.core.exceptions import AppError, AuthError, UserNotFoundError
from app.core.security import create_access_token
from app.modules.identity import service
from app.modules.identity.dependencies import get_current_user, require_roles
from app.modules.identity.schemas import (
    LoginRequest, Token, UserCreate, UserResponse, UserUpdate,
    UserFilterQuery, UserListResponse,
)

class IdentityRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()
        async def handle(request):
            try:
                return await handler(request)
            except RequestValidationError:
                return JSONResponse(status_code=422, content={"error": {
                    "code": "INVALID_INPUT", "message": "Invalid request fields", "details": {}}})
            except AppError as exc:
                code = getattr(exc, "code", "INVALID_INPUT")
                if isinstance(exc, AuthError):
                    code = "INVALID_CREDENTIALS"
                elif isinstance(exc, UserNotFoundError):
                    code = "USER_NOT_FOUND"
                return JSONResponse(status_code=exc.status_code, content={"error": {
                    "code": code, "message": exc.message, "details": {}}},
                    headers={"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None)
        return handle


auth_router = APIRouter(prefix="/auth", tags=["Auth"], route_class=IdentityRoute)
users_router = APIRouter(prefix="/users", tags=["Users (legacy)"],
                         dependencies=[Depends(require_roles("Manager"))], route_class=IdentityRoute)
manager_router = APIRouter(prefix="/manager/users", tags=["Manager users"],
                           dependencies=[Depends(require_roles("Manager"))], route_class=IdentityRoute)

@auth_router.post("/login", response_model=Token, summary="Authenticate an active account")
def login(payload: LoginRequest):
    user = service.authenticate_user(payload.email, payload.password)
    return {"access_token": create_access_token(user["id"]), "token_type": "bearer", "user": user}

@auth_router.get("/me", response_model=UserResponse, summary="Read own account and role profile")
def me(user: dict = Depends(get_current_user)):
    return user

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
def create_user(payload: UserCreate):
    return service.create_user(payload)

@users_router.patch("/{user_id}", response_model=UserResponse, deprecated=True)
@manager_router.patch("/{user_id}", response_model=UserResponse, summary="Update account and matching role profile atomically")
def update_user(payload: UserUpdate, user_id: int = Path(gt=0)):
    return service.update_user(user_id, payload.model_dump(exclude_unset=True))

router = APIRouter()
router.include_router(auth_router)
router.include_router(users_router)
router.include_router(manager_router)
