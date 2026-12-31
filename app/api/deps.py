from collections.abc import Callable

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db.session import get_db_session
from app.repositories.auth_repository import AuthRepository, AuthenticatedUser
from app.services.auth_service import AuthenticationError, AuthService

bearer_scheme = HTTPBearer(auto_error=False)


def get_auth_service(
    request: Request,
    session: Session = Depends(get_db_session),
) -> AuthService:
    """Provide an AuthService backed by the request DB session and app settings."""
    return AuthService(AuthRepository(session), request.app.state.settings)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    auth_service: AuthService = Depends(get_auth_service),
) -> AuthenticatedUser:
    """Authenticate a bearer JWT and return the active user principal."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        return auth_service.resolve_user_from_token(credentials.credentials)
    except AuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def require_roles(*required_roles: str) -> Callable[..., AuthenticatedUser]:
    """Return a dependency enforcing that the caller holds at least one role."""

    def _checker(
        current_user: AuthenticatedUser = Depends(get_current_user),
    ) -> AuthenticatedUser:
        if not current_user.has_any_role(*required_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have the required role for this operation.",
            )
        return current_user

    return _checker
