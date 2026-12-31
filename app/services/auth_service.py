from uuid import UUID

from app.core.config import Settings
from app.core.security import (
    InvalidTokenError,
    create_access_token,
    decode_access_token,
    verify_password,
)
from app.repositories.auth_repository import AuthRepository, AuthenticatedUser
from app.schemas.auth import (
    FacilityPermissionResponse,
    LoginRequest,
    TokenResponse,
    UserProfileResponse,
)


class AuthenticationError(Exception):
    """Raised when login credentials or bearer tokens cannot be verified."""


class AuthService:
    """Application service handling authentication and identity resolution."""

    def __init__(self, repository: AuthRepository, settings: Settings) -> None:
        self._repository = repository
        self._settings = settings

    def login(self, payload: LoginRequest) -> TokenResponse:
        record = self._repository.get_user_by_email(payload.email)
        if record is None or not record.user.is_active:
            raise AuthenticationError("Invalid email or password.")

        if not verify_password(payload.password, record.user.password_hash):
            raise AuthenticationError("Invalid email or password.")

        principal = self._repository.get_authenticated_user(record.user.id)
        if principal is None:
            raise AuthenticationError("User account or organisation is inactive.")

        token, expires_in = create_access_token(
            user_id=principal.id,
            organisation_id=principal.organisation_id,
            secret_key=self._settings.jwt_secret_key,
            algorithm=self._settings.jwt_algorithm,
            expires_minutes=self._settings.jwt_access_token_expire_minutes,
        )
        return TokenResponse(access_token=token, expires_in=expires_in)

    def resolve_user_from_token(self, token: str) -> AuthenticatedUser:
        try:
            claims = decode_access_token(
                token,
                secret_key=self._settings.jwt_secret_key,
                algorithm=self._settings.jwt_algorithm,
            )
            user_id = UUID(claims["sub"])
            org_id = UUID(claims["org_id"])
        except (InvalidTokenError, ValueError, TypeError) as exc:
            raise AuthenticationError("Invalid or expired access token.") from exc

        principal = self._repository.get_authenticated_user(user_id)
        if principal is None or principal.organisation_id != org_id:
            raise AuthenticationError("Invalid or expired access token.")

        return principal

    @staticmethod
    def build_profile(user: AuthenticatedUser) -> UserProfileResponse:
        permissions = sorted(
            (
                FacilityPermissionResponse(
                    facility_id=facility_id,
                    facility_code=facility_code,
                    permission=permission,
                )
                for facility_id, facility_code, permission in user.facility_permissions
            ),
            key=lambda item: (item.facility_code, item.permission),
        )
        return UserProfileResponse(
            id=user.id,
            email=user.email,
            organisation_id=user.organisation_id,
            organisation_code=user.organisation_code,
            roles=sorted(user.roles),
            facility_permissions=permissions,
        )
