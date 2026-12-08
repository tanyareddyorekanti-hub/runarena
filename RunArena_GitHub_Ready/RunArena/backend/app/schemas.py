from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=24, pattern=r"^[A-Za-z0-9_]+$")
    password: str = Field(min_length=10, max_length=128)

    @field_validator("username")
    @classmethod
    def trim_username(cls, value: str) -> str:
        return value.strip()


class LoginRequest(BaseModel):
    username: str = Field(min_length=3, max_length=24)
    password: str = Field(min_length=1, max_length=128)


class SubmissionRequest(BaseModel):
    problem_slug: str = Field(min_length=1, max_length=80)
    language: Literal["python", "cpp", "java"]
    source_code: str = Field(min_length=1, max_length=50000)


class UserResponse(BaseModel):
    id: str
    username: str
    created_at: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
