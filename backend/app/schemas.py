from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, model_validator

from .services.passwords import MAX_LENGTH, check_strength

Role = Literal["admin", "analyst", "viewer"]
Status = Literal["active", "disabled"]
Email = Annotated[EmailStr, Field(max_length=254), AfterValidator(str.lower)]


class Request(BaseModel):
    # Unknown fields are rejected, so extra attributes cannot be slipped into a write.
    model_config = ConfigDict(extra="forbid")


class LoginRequest(Request):
    # No strength rule here: it applies when a password is set, not when it is used.
    email: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=MAX_LENGTH)


class CreateUserRequest(Request):
    email: Email
    password: Annotated[str, AfterValidator(check_strength)]
    role: Role


class UpdateUserRequest(Request):
    role: Role | None = None
    status: Status | None = None

    @model_validator(mode="after")
    def something_to_change(self):
        if self.role is None and self.status is None:
            raise ValueError("Provide role or status")
        return self


class UserOut(BaseModel):
    """The only shape a user is returned in. It has no password field."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    role: Role
    status: Status


class ChangePasswordRequest(Request):
    currentPassword: str = Field(min_length=1, max_length=MAX_LENGTH)
    newPassword: Annotated[str, AfterValidator(check_strength)]


class SessionUser(UserOut):
    """The signed-in user. The flag is only in the response while it is true."""

    mustChangePassword: bool = False


class LoginUser(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    role: Role
    mustChangePassword: bool = False


class LoginResponse(BaseModel):
    token: str
    user: LoginUser


class EventOut(BaseModel):
    """An event as docs/api_contract.md shows it, plus userId. Viewers get no IP addresses."""

    id: str
    timestamp: datetime
    severity: Literal["HIGH", "MEDIUM", "LOW"]
    title: str
    description: str
    assetHostname: str
    assetIp: str | None = None
    sourceIp: str | None = None
    tags: list[str]
    userId: str | None  # None once the owner is deleted
