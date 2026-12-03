"""The logged-in student's academic record: /api/me/academic-profile,
/api/me/grades, /api/me/academic-summary

Students only. Like /api/me/registrations, the student is always taken from
the JWT - there is no user id in these URLs, so nobody can read another
student's profile, grades or GPA through them.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_student
from app.models import User
from app.schemas import AcademicProfileOut, AcademicSummaryOut, MyGradesOut
from app.services import academics as academic_service

router = APIRouter(prefix="/me", tags=["my academic record"])


@router.get("/academic-profile", response_model=AcademicProfileOut)
def my_academic_profile(student: User = Depends(require_student), db: Session = Depends(get_db)):
    """Faculty, specialty, department, year of study... 404 err.profileNotFound if not set up yet."""
    return academic_service.get_profile(db, student.id)


@router.get("/grades", response_model=MyGradesOut)
def my_grades(student: User = Depends(require_student), db: Session = Depends(get_db)):
    """All my final grades, oldest term first (completed courses)."""
    return academic_service.my_grades(db, student.id)


@router.get("/academic-summary", response_model=AcademicSummaryOut)
def my_academic_summary(student: User = Depends(require_student), db: Session = Depends(get_db)):
    """GPA (cumulative, per term, current term), earned credits, degree progress."""
    return academic_service.academic_summary(db, student.id)
