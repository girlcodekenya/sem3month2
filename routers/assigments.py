from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from database import get_db
from models import User, Assignment, AssignmentComment, UserRole, AssignmentStatus
from schemas import (
    AssignmentCreate, AssignmentResponse, AssignmentUpdate,
    CommentCreate, CommentResponse, GradeCreate, StatusUpdate, PaginatedResponse
)
from auth_utils import get_current_user, get_student_user, get_teacher_user
from typing import Optional, List
from datetime import datetime
import os
import shutil
import math

router = APIRouter()

def save_file(file: UploadFile) -> str:
    upload_dir = "uploads"
    os.makedirs(upload_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{timestamp}_{file.filename}"
    file_path = os.path.join(upload_dir, filename)
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    return file_path

@router.post("/submit", response_model=AssignmentResponse, status_code=status.HTTP_201_CREATED)
async def submit_assignment(
    subject: str = Form(...),
    title: str = Form(...),
    description: Optional[str] = Form(None),
    due_date: Optional[str] = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_student_user)
):
    file_url = save_file(file)
    
    due_date_obj = None
    if due_date:
        try:
            due_date_obj = datetime.fromisoformat(due_date)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid date format. Use ISO format (YYYY-MM-DDTHH:MM:SS)"
            )
    
    new_assignment = Assignment(
        student_id=current_user.id,
        subject=subject,
        title=title,
        description=description,
        file_url=file_url,
        due_date=due_date_obj,
        status=AssignmentStatus.SUBMITTED
    )
    
    db.add(new_assignment)
    db.commit()
    db.refresh(new_assignment)
    
    return new_assignment

@router.get("/", response_model=PaginatedResponse)
def list_assignments(
    page: int = 1,
    limit: int = 20,
    sort: str = "-created_at",
    student_id: Optional[int] = None,
    subject: Optional[str] = None,
    status: Optional[AssignmentStatus] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_teacher_user)
):
    query = db.query(Assignment)
    
    if student_id:
        query = query.filter(Assignment.student_id == student_id)
    
    if subject:
        query = query.filter(Assignment.subject.ilike(f"%{subject}%"))
    
    if status:
        query = query.filter(Assignment.status == status)
    
    if from_date:
        try:
            from_date_obj = datetime.fromisoformat(from_date)
            query = query.filter(Assignment.created_at >= from_date_obj)
        except ValueError:
            pass
    
    if to_date:
        try:
            to_date_obj = datetime.fromisoformat(to_date)
            query = query.filter(Assignment.created_at <= to_date_obj)
        except ValueError:
            pass
    
    sort_column = Assignment.created_at
    sort_order = "desc"
    
    if sort.startswith("-"):
        sort_field = sort[1:]
        sort_order = "desc"
    else:
        sort_field = sort
        sort_order = "asc"
    
    if hasattr(Assignment, sort_field):
        sort_column = getattr(Assignment, sort_field)
    
    if sort_order == "desc":
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())
    
    total = query.count()
    pages = math.ceil(total / limit)
    
    assignments = query.offset((page - 1) * limit).limit(limit).all()
    
    return {
        "items": assignments,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": pages
    }

@router.get("/mine", response_model=List[AssignmentResponse])
def list_my_assignments(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_student_user)
):
    assignments = db.query(Assignment).filter(
        Assignment.student_id == current_user.id
    ).order_by(Assignment.created_at.desc()).all()
    
    return assignments

@router.get("/{assignment_id}", response_model=AssignmentResponse)
def get_assignment(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    assignment = db.query(Assignment).filter(Assignment.id == assignment_id).first()
    
    if not assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assignment not found"
        )
    
    if current_user.role == UserRole.STUDENT and assignment.student_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this assignment"
        )
    
    return assignment

@router.patch("/{assignment_id}", response_model=AssignmentResponse)
async def update_assignment(
    assignment_id: int,
    description: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_student_user)
):
    assignment = db.query(Assignment).filter(Assignment.id == assignment_id).first()
    
    if not assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assignment not found"
        )
    
    if assignment.student_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this assignment"
        )
    
    if assignment.status == AssignmentStatus.GRADED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot update graded assignment"
        )
    
    if description is not None:
        assignment.description = description
    
    if file:
        if assignment.file_url and os.path.exists(assignment.file_url):
            os.remove(assignment.file_url)
        
        assignment.file_url = save_file(file)
    
    db.commit()
    db.refresh(assignment)
    
    return assignment

@router.post("/{assignment_id}/comment", response_model=CommentResponse, status_code=status.HTTP_201_CREATED)
def add_comment(
    assignment_id: int,
    comment_data: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_teacher_user)
):
    assignment = db.query(Assignment).filter(Assignment.id == assignment_id).first()
    
    if not assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assignment not found"
        )
    
    new_comment = AssignmentComment(
        assignment_id=assignment_id,
        teacher_id=current_user.id,
        comment=comment_data.comment
    )
    
    db.add(new_comment)
    db.commit()
    db.refresh(new_comment)
    
    return new_comment

@router.post("/{assignment_id}/grade", response_model=AssignmentResponse)
def grade_assignment(
    assignment_id: int,
    grade_data: GradeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_teacher_user)
):
    assignment = db.query(Assignment).filter(Assignment.id == assignment_id).first()
    
    if not assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assignment not found"
        )
    
    assignment.score = grade_data.score
    assignment.status = AssignmentStatus.GRADED
    
    if grade_data.feedback:
        feedback_comment = AssignmentComment(
            assignment_id=assignment_id,
            teacher_id=current_user.id,
            comment=f"Grade: {grade_data.score}/100 - {grade_data.feedback}"
        )
        db.add(feedback_comment)
    
    db.commit()
    db.refresh(assignment)
    
    return assignment

@router.patch("/{assignment_id}/status", response_model=AssignmentResponse)
def update_status(
    assignment_id: int,
    status_data: StatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_teacher_user)
):
    assignment = db.query(Assignment).filter(Assignment.id == assignment_id).first()
    
    if not assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assignment not found"
        )
    
    assignment.status = status_data.status
    
    db.commit()
    db.refresh(assignment)
    
    return assignment