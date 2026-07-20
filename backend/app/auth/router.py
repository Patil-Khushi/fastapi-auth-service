"""Auth router — one handler per operationId, paths match openapi.yaml exactly."""
from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.auth import service
from app.auth.schemas import (
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    ResetPasswordRequest,
    TokenPair,
    UserResponse,
)
from app.common.errors import AppError, InvalidTokenError, UnauthorizedError
from app.common.responses import error_response
from app.core.dependencies import get_current_user
from app.core.rate_limit import check_forgot_password_rate_limit, check_login_rate_limit
from app.db.database import get_db
from app.models.user import User
from app.config.settings import get_settings
from app.core.security import sha256_hash
from app.auth.repository import RefreshTokenRepository

ROUTER_PREFIX = "/auth"

router = APIRouter(prefix=ROUTER_PREFIX, tags=["auth"])

_REFRESH_COOKIE = "refresh_token"
_COOKIE_SAMESITE = "lax"

_settings = get_settings()


def _set_refresh_cookie(response: Response, raw_token: str, max_age: int) -> None:
    response.set_cookie(
        key=_REFRESH_COOKIE,
        value=raw_token,
        httponly=True,
        samesite=_COOKIE_SAMESITE,
        secure=False,  # set to True behind HTTPS in production
        max_age=max_age,
        path="/",
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(key=_REFRESH_COOKIE, path="/")


def _remember_me_max_age(remember_me: bool) -> int:
    """Return cookie max_age in seconds based on the remember_me flag."""
    days = (
        _settings.refresh_token_ttl_days_extended
        if remember_me
        else _settings.refresh_token_ttl_days
    )
    return days * 24 * 3600


# ---------------------------------------------------------------------------
# POST /auth/register
# ---------------------------------------------------------------------------


@router.post(
    "/register",
    response_model=TokenPair,
    status_code=status.HTTP_201_CREATED,
    operation_id="register",
)
def register(
    body: RegisterRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> TokenPair:
    pair, raw_refresh = service.register_user(
        db=db,
        full_name=body.full_name,
        email=body.email,
        password=body.password,
        confirm_password=body.confirm_password,
        accept_terms=body.accept_terms,
    )
    # Registration always uses the default (non-extended) TTL
    _set_refresh_cookie(response, raw_refresh, max_age=_remember_me_max_age(False))
    return pair


# ---------------------------------------------------------------------------
# POST /auth/login
# ---------------------------------------------------------------------------


@router.post(
    "/login",
    response_model=TokenPair,
    status_code=status.HTTP_200_OK,
    operation_id="login",
)
def login(
    body: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> TokenPair:
    client_ip = request.client.host if request.client else "unknown"
    check_login_rate_limit(client_ip)

    pair, raw_refresh = service.authenticate_user(
        db=db,
        email=body.email,
        password=body.password,
        remember_me=body.remember_me,
    )
    # Set cookie lifetime based on remember_me: extended when True, normal when False
    _set_refresh_cookie(
        response,
        raw_refresh,
        max_age=_remember_me_max_age(body.remember_me),
    )
    return pair


# ---------------------------------------------------------------------------
# POST /auth/refresh
# ---------------------------------------------------------------------------


@router.post(
    "/refresh",
    status_code=status.HTTP_200_OK,
    operation_id="refresh",
)
def refresh(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> dict:
    raw = request.cookies.get(_REFRESH_COOKIE)
    if not raw:
        raise InvalidTokenError("Your session has expired. Please sign in again.")

    new_access, new_raw, _user_id, new_expires = service.refresh_access_token(db, raw)

    # Look up the newly created token to determine the effective remember_me flag
    # so the cookie lifetime is correctly preserved across rotations.
    new_hash = sha256_hash(new_raw)
    rt_repo = RefreshTokenRepository(db)
    new_token = rt_repo.get_by_hash(new_hash)
    effective_remember_me = new_token.remember_me if new_token else False

    _set_refresh_cookie(
        response,
        new_raw,
        max_age=_remember_me_max_age(effective_remember_me),
    )
    return {"access_token": new_access, "token_type": "bearer"}


# ---------------------------------------------------------------------------
# POST /auth/logout
# ---------------------------------------------------------------------------


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    operation_id="logout",
)
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> None:
    raw = request.cookies.get(_REFRESH_COOKIE)
    if raw:
        service.logout_user(db, raw)
    _clear_refresh_cookie(response)


# ---------------------------------------------------------------------------
# GET /auth/me
# ---------------------------------------------------------------------------


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    operation_id="me",
)
def me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse(
        id=str(current_user.id),
        full_name=current_user.full_name,
        email=current_user.email,
        created_at=current_user.created_at,
    )


# ---------------------------------------------------------------------------
# POST /auth/forgot-password
# ---------------------------------------------------------------------------


@router.post(
    "/forgot-password",
    response_model=MessageResponse,
    status_code=status.HTTP_202_ACCEPTED,
    operation_id="forgotPassword",
)
def forgot_password(
    body: ForgotPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> MessageResponse:
    client_ip = request.client.host if request.client else "unknown"
    check_forgot_password_rate_limit(client_ip)

    service.forgot_password(db, body.email)
    return MessageResponse(
        message="If an account exists for that email, a reset link is on its way."
    )


# ---------------------------------------------------------------------------
# POST /auth/reset-password
# ---------------------------------------------------------------------------


@router.post(
    "/reset-password",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    operation_id="resetPassword",
)
def reset_password(
    body: ResetPasswordRequest,
    db: Session = Depends(get_db),
) -> MessageResponse:
    service.reset_password(
        db=db,
        raw_token=body.token,
        password=body.password,
        confirm_password=body.confirm_password,
    )
    return MessageResponse(
        message="Your password has been updated. You can now sign in."
    )
