from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status

from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    RegisterRequest,
    RegisterResponse,
    UserPublic,
)
from app.services.auth import AuthError, AuthService

router = APIRouter(prefix="/api/auth", tags=["auth"])


def get_auth_service(request: Request) -> AuthService:
    return request.app.state.auth_service


def get_current_user(
    request: Request,
    authorization: Optional[str] = Header(default=None),
    token: Optional[str] = Query(default=None),
) -> UserPublic:
    """Resolve authenticated user from Authorization Bearer header or SSE ?token= query param."""
    bearer_token: Optional[str] = None
    if authorization and authorization.lower().startswith("bearer "):
        bearer_token = authorization.split(" ", 1)[1].strip()
    elif token:
        bearer_token = token.strip()

    if not bearer_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please log in.",
        )

    auth_service = get_auth_service(request)
    user = auth_service.get_user_from_token(bearer_token)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired or invalid token. Please log in again.",
        )
    return user


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, request: Request) -> RegisterResponse:
    auth_service = get_auth_service(request)
    try:
        user = auth_service.register_user(
            name=payload.name,
            email=payload.email,
            username=payload.username,
            password=payload.password,
            confirm_password=payload.confirm_password,
        )
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return RegisterResponse(message="Account created successfully. Please log in.", user=user)


@router.post("/login", response_model=LoginResponse)
async def login(payload: LoginRequest, request: Request) -> LoginResponse:
    auth_service = get_auth_service(request)
    try:
        access_token, user = auth_service.authenticate_user(payload.email, payload.password)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return LoginResponse(access_token=access_token, user=user)


@router.get("/me", response_model=UserPublic)
async def get_me(current_user: UserPublic = Depends(get_current_user)) -> UserPublic:
    return current_user
