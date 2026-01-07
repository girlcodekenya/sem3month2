from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
from models import User, UserRole
from schemas import StudentRegister, UserResponse
from auth_utils import hash_password, get_current_user

router = APIRouter()

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_student(student_data: StudentRegister, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.email == student_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    new_student = User(
        name=student_data.name,
        email=student_data.email,
        password_hash=hash_password(student_data.password),
        role=UserRole.STUDENT
    )
    
    db.add(new_student)
    db.commit()
    db.refresh(new_student)
    
    return new_student

@router.get("/{id}", response_model=UserResponse)
def get_student(id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    student = db.query(User).filter(User.id == id, User.role == UserRole.STUDENT).first()
    
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found"
        )
    
    return student