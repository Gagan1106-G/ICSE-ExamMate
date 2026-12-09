
from pydantic import BaseModel, EmailStr, Field, ConfigDict


class StudentRegister(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class StudentLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class StudentResponse(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    class_name: str
    board: str
    role: str

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    student: StudentResponse
