from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime
from models import UserRole, AssignmentStatus

class UserRegister(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: UserRole

class StudentRegister(BaseModel):
    name: str
    email: EmailStr
    password: str

class TeacherRegister(BaseModel):
    name: str
    email: EmailStr
    password: str
    admin_code: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class TokenRefresh(BaseModel):
    refresh_token: str

class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    role: UserRole
    created_at: datetime
    
    class Config:
        from_attributes = True

class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None

class AssignmentCreate(BaseModel):
    subject: str
    title: str
    description: Optional[str] = None
    due_date: Optional[datetime] = None

class AssignmentUpdate(BaseModel):
    description: Optional[str] = None

class AssignmentResponse(BaseModel):
    id: int
    student_id: int
    subject: str
    title: str
    description: Optional[str]
    file_url: str
    status: AssignmentStatus
    score: Optional[float]
    due_date: Optional[datetime]
    created_at: datetime
    updated_at: Optional[datetime]
    student: UserResponse
    
    class Config:
        from_attributes = True

class CommentCreate(BaseModel):
    comment: str

class CommentResponse(BaseModel):
    id: int
    assignment_id: int
    teacher_id: int
    comment: str
    created_at: datetime
    teacher: UserResponse
    
    class Config:
        from_attributes = True

class GradeCreate(BaseModel):
    score: float = Field(ge=0, le=100)
    feedback: Optional[str] = None

class StatusUpdate(BaseModel):
    status: AssignmentStatus

class PaginatedResponse(BaseModel):
    items: List[AssignmentResponse]
    total: int
    page: int
    limit: int
    pages: int