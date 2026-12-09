
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy import select
from datetime import datetime, timedelta, timezone

from app.database.connection import get_db
from app.models.student import Student
from app.schemas.student import (
    StudentRegister,
    StudentLogin,
    StudentResponse,
    TokenResponse
)
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token
)


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)

bearer_scheme = HTTPBearer()

@router.post(
    "/register",
    response_model=StudentResponse,
    status_code=status.HTTP_201_CREATED
)
def register_student(
    student_data: StudentRegister,
    db: Session = Depends(get_db)
):
    email = str(student_data.email).lower()

    existing_student = db.scalar(
        select(Student).where(Student.email == email)
    )

    if existing_student:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists."
        )

    student = Student(
        full_name=student_data.full_name.strip(),
        email=email,
        hashed_password=hash_password(student_data.password)
    )

    db.add(student)
    db.commit()
    db.refresh(student)

    return student


@router.post(
    "/login",
    response_model=TokenResponse
)
def login_student(
    login_data: StudentLogin,
    db: Session = Depends(get_db)
):
    email = str(login_data.email).lower()

    student = db.scalar(
        select(Student).where(Student.email == email)
    )

    if not student or not verify_password(
        login_data.password,
        student.hashed_password
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password."
        )

    if not student.is_active:
        raise HTTPException(
            status_code=403,
            detail="This account is currently inactive."
        )

    token = create_access_token(student.id)

    return {
        "access_token": token,
        "token_type": "bearer",
        "student": student
    }


def get_current_student(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db)
):
    token = credentials.credentials
    student_id = decode_access_token(token)

    if student_id is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired access token."
        )

    student = db.get(Student, student_id)

    if not student or not student.is_active:
        raise HTTPException(
            status_code=401,
            detail="Student account not found or inactive."
        )

    return student

@router.get("/me", response_model=StudentResponse)
def get_my_profile(
    current_student: Student = Depends(get_current_student)
):
    return current_student

def get_current_reviewer(
    current_student: Student = Depends(get_current_student),
):
    if current_student.role not in ("reviewer", "admin"):
        raise HTTPException(
            status_code=403,
            detail="Reviewer permissions are required.",
        )
    return current_student
def get_current_admin(
    current_student: Student = Depends(get_current_student),
):
    if current_student.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Administrator permissions are required.",
        )
    return current_student
