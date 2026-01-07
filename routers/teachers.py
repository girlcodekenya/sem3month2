from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
from models import User, UserRole
from schemas import TeacherRegister, UserResponse
from auth_utils import hash_password, get_current_user
import os

router = APIRouter()

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_teacher(teacher_data: TeacherRegister, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.email == teacher_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    admin_code = os.getenv("ADMIN_CODE", "teacher123")
    if teacher_data.admin_code != admin_code:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid admin code"
        )
    
    new_teacher = User(
        name=teacher_data.name,
        email=teacher_data.email,
        password_hash=hash_password(teacher_data.password),
        role=UserRole.TEACHER
    )
    
    db.add(new_teacher)
    db.commit()
    db.refresh(new_teacher)
    
    return new_teacher

@router.get("/{id}", response_model=UserResponse)
def get_teacher(id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    teacher = db.query(User).filter(
        User.id == id,
        User.role.in_([UserRole.TEACHER, UserRole.ADMIN])
    ).first()
    
    if not teacher:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Teacher not found"
        )
    
    return teacher