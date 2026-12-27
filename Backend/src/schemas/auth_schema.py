import re
from datetime import datetime
from pydantic import BaseModel, EmailStr, field_validator, model_validator

COMMON_WEAK_PASSWORDS = {
    "password", "password123", "12345678", "123456789", "qwerty123",
    "admin123", "welcome1", "letmein1", "Pass@123", "Test@123",
}


class UserRegister(BaseModel):
    username: str
    email: EmailStr
    password: str

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Name must be at least 2 characters.")
        return cleaned

    @field_validator("password")
    @classmethod
    def validate_strong_password(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long.")
        if any(ch.isspace() for ch in v):
            raise ValueError("Password cannot contain spaces.")
        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must include at least one uppercase letter.")
        if not re.search(r"[a-z]", v):
            raise ValueError("Password must include at least one lowercase letter.")
        if not re.search(r"\d", v):
            raise ValueError("Password must include at least one number.")
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>\-_+=]", v):
            raise ValueError("Password must include at least one special character (e.g. @, #, $, !).")
        if v.lower() in {p.lower() for p in COMMON_WEAK_PASSWORDS}:
            raise ValueError("This password is too common. Please choose a more unique password.")
        return v

    @model_validator(mode="after")
    def validate_password_not_personal(self):
        pwd_low = self.password.lower()
        email_local = str(self.email).split("@")[0].lower()
        if len(email_local) >= 4 and email_local in pwd_low:
            raise ValueError("Password should not contain your email address.")
        name_parts = [p.lower() for p in self.username.split() if len(p) >= 4]
        if any(part in pwd_low for part in name_parts):
            raise ValueError("Password should not contain your name.")
        return self


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    created_at: datetime

    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
