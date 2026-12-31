from uuid import UUID

from pydantic import EmailStr, Field

from app.schemas.base import APIBaseModel


class LoginRequest(APIBaseModel):
    """Credentials submitted by a user to obtain a bearer token."""

    email: EmailStr
    password: str = Field(..., min_length=1, max_length=256)


class TokenResponse(APIBaseModel):
    """Bearer access token response returned after successful login."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int


class FacilityPermissionResponse(APIBaseModel):
    """A facility-scoped permission granted to the authenticated user."""

    facility_id: UUID
    facility_code: str
    permission: str


class UserProfileResponse(APIBaseModel):
    """Profile and access scope of the currently authenticated user."""

    id: UUID
    email: str
    organisation_id: UUID
    organisation_code: str
    roles: list[str]
    facility_permissions: list[FacilityPermissionResponse]
