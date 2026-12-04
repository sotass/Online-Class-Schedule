"""Teacher area: /api/teacher/... (teacher role only)."""

from typing import Optional

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_teacher
from app.models import User
from app.schemas import (
    CourseOut,
    GradeCreate,
    GradeUpdate,
    StaffProfileOut,
    TeacherGradeOut,
    TeacherStudentsOut,
)
from app.services import academics as academic_service
from app.services import courses as course_service
from app.services import staff as staff_service

router = APIRouter(prefix="/teacher", tags=["teacher"])


@router.get("/courses", response_model=list[CourseOut])
def my_courses(teacher: User = Depends(require_teacher), db: Session = Depends(get_db)) -> list[CourseOut]:
    """Courses assigned to the logged-in teacher account."""
    return course_service.teacher_courses(db, teacher)


@router.get("/profile", response_model=StaffProfileOut)
def my_profile(teacher: User = Depends(require_teacher), db: Session = Depends(get_db)) -> StaffProfileOut:
    """My staff profile (faculty, department, position, office). 404 err.profileNotFound."""
    return staff_service.get_staff_profile(db, teacher.id)


# ---------------------------------------------------------------- grades (Stage 2)

@router.get("/students", response_model=TeacherStudentsOut)
def my_students(
    courseId: Optional[int] = Query(default=None, gt=0),
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> TeacherStudentsOut:
    """Students registered in MY courses, with their grade for the current term.

    ``?courseId=`` limits the list to one of my courses (403 err.notYourCourse otherwise).
    """
    return academic_service.teacher_students(db, teacher, courseId)


@router.post("/grades", response_model=TeacherGradeOut, status_code=status.HTTP_201_CREATED)
def give_grade(data: GradeCreate, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    """Final grade for a student of my course in the current term.

    403 err.notYourCourse, 404 err.notFound / err.studentNotFound,
    409 err.notRegistered / err.gradeExists {id} / err.noCurrentTerm.
    """
    return academic_service.create_grade(db, teacher, data.courseId, data.userId, data.letter)


@router.put("/grades/{grade_id}", response_model=TeacherGradeOut)
def change_grade(
    data: GradeUpdate,
    grade_id: int = Path(gt=0),
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    """Change a grade of my course (current term only).

    404 err.gradeNotFound, 403 err.notYourCourse, 409 err.termClosed.
    """
    return academic_service.update_grade(db, teacher, grade_id, data.letter)
