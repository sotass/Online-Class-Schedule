"""Admin-only management: /api/admin/users, /api/admin/courses,
/api/admin/academic-profiles and /api/admin/terms (Stage 2),
/api/admin/users/{id} update/delete, /api/admin/registrations and
/api/admin/staff-profiles (Stage 3)."""

from typing import Optional

from fastapi import APIRouter, Depends, Path, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_admin
from app.models import User
from app.roles import Role
from app.schemas import (
    AcademicProfileIn,
    AcademicProfileOut,
    AdminRegistrationOut,
    AdminUserCreate,
    AdminUserUpdate,
    CourseIn,
    CourseOut,
    StaffProfileIn,
    StaffProfileOut,
    TermIn,
    TermOut,
    UserOut,
)
from app.services import academics as academic_service
from app.services import auth as auth_service
from app.services import courses as course_service
from app.services import staff as staff_service
from app.services import users as user_service

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


# ---------------------------------------------------------------- users

@router.get("/users", response_model=list[UserOut])
def list_users(role: Optional[Role] = None, db: Session = Depends(get_db)) -> list[User]:
    """All accounts; ``?role=teacher`` lists the teachers a course can be assigned to."""
    query = select(User).order_by(User.id)
    if role is not None:
        query = query.where(User.role == role)
    return list(db.scalars(query))


@router.post("/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(data: AdminUserCreate, db: Session = Depends(get_db)) -> User:
    """Create an account with any role, e.g. a teacher."""
    return auth_service.create_user(
        db,
        name=data.name,
        email=data.email,
        password=data.password,
        role=data.role,
        student_id=data.student_id,
    )


@router.get("/users/{user_id}", response_model=UserOut)
def get_user(user_id: int = Path(gt=0), db: Session = Depends(get_db)) -> User:
    """One account. 404 err.userNotFound."""
    return user_service.get_user(db, user_id)


@router.put("/users/{user_id}", response_model=UserOut)
def update_user(
    data: AdminUserUpdate,
    user_id: int = Path(gt=0),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> User:
    """Full update of an account (name, email, role, studentId; ``password`` optional).

    404 err.userNotFound, 409 auth.emailTaken / auth.idTaken / err.selfRoleChange /
    err.teacherHasCourses {count} / err.userHasGrades {count} / err.userHasRegistrations {count}.
    """
    return user_service.update_user(db, user_id, data, admin)


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: int = Path(gt=0),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> Response:
    """Delete an account (its registrations and profiles go with it).

    404 err.userNotFound, 409 err.cannotDeleteSelf / err.teacherHasCourses {count} /
    err.userHasGrades {count} / err.teacherHasGrades {count}.
    """
    user_service.delete_user(db, user_id, admin)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------- courses

@router.post("/courses", response_model=CourseOut, status_code=status.HTTP_201_CREATED)
def create_course(data: CourseIn, db: Session = Depends(get_db)) -> CourseOut:
    return course_service.create_course(db, data)


@router.put("/courses/{course_id}", response_model=CourseOut)
def update_course(data: CourseIn, course_id: int = Path(gt=0), db: Session = Depends(get_db)) -> CourseOut:
    """Full update: send the complete course (all languages), like for creation."""
    return course_service.update_course(db, course_id, data)


@router.delete("/courses/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course(course_id: int = Path(gt=0), db: Session = Depends(get_db)) -> Response:
    course_service.delete_course(db, course_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------- academic profiles (Stage 2)

@router.get("/academic-profiles", response_model=list[AcademicProfileOut])
def list_academic_profiles(db: Session = Depends(get_db)) -> list[AcademicProfileOut]:
    return academic_service.list_profiles(db)


@router.get("/users/{user_id}/academic-profile", response_model=AcademicProfileOut)
def get_academic_profile(user_id: int = Path(gt=0), db: Session = Depends(get_db)) -> AcademicProfileOut:
    return academic_service.get_profile(db, user_id)


@router.put("/users/{user_id}/academic-profile", response_model=AcademicProfileOut)
def save_academic_profile(
    data: AcademicProfileIn,
    response: Response,
    user_id: int = Path(gt=0),
    db: Session = Depends(get_db),
) -> AcademicProfileOut:
    """Create (201) or fully replace (200) a student's academic profile.

    404 err.studentNotFound, 409 err.notStudent (teachers/admins have no academic profile).
    """
    profile, created = academic_service.save_profile(db, user_id, data)
    response.status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
    return profile


@router.delete("/users/{user_id}/academic-profile", status_code=status.HTTP_204_NO_CONTENT)
def delete_academic_profile(user_id: int = Path(gt=0), db: Session = Depends(get_db)) -> Response:
    academic_service.delete_profile(db, user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------- staff profiles (Stage 3)

@router.get("/staff-profiles", response_model=list[StaffProfileOut])
def list_staff_profiles(db: Session = Depends(get_db)) -> list[StaffProfileOut]:
    return staff_service.list_staff_profiles(db)


@router.get("/users/{user_id}/staff-profile", response_model=StaffProfileOut)
def get_staff_profile(user_id: int = Path(gt=0), db: Session = Depends(get_db)) -> StaffProfileOut:
    """404 err.userNotFound / err.profileNotFound, 409 err.notTeacher."""
    return staff_service.get_staff_profile(db, user_id)


@router.put("/users/{user_id}/staff-profile", response_model=StaffProfileOut)
def save_staff_profile(
    data: StaffProfileIn,
    response: Response,
    user_id: int = Path(gt=0),
    db: Session = Depends(get_db),
) -> StaffProfileOut:
    """Create (201) or fully replace (200) a teacher's staff profile.

    404 err.userNotFound, 409 err.notTeacher.
    """
    profile, created = staff_service.save_staff_profile(db, user_id, data)
    response.status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
    return profile


@router.delete("/users/{user_id}/staff-profile", status_code=status.HTTP_204_NO_CONTENT)
def delete_staff_profile(user_id: int = Path(gt=0), db: Session = Depends(get_db)) -> Response:
    staff_service.delete_staff_profile(db, user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------- registrations (Stage 3)

@router.get("/registrations", response_model=list[AdminRegistrationOut])
def list_registrations(
    termId: Optional[int] = Query(default=None, gt=0),
    courseId: Optional[int] = Query(default=None, gt=0),
    userId: Optional[int] = Query(default=None, gt=0),
    db: Session = Depends(get_db),
) -> list[AdminRegistrationOut]:
    """All registrations of a term (default: the current term).

    ``?courseId=`` / ``?userId=`` filter further. 404 err.termNotFound.
    """
    return user_service.list_registrations(db, term_id=termId, course_id=courseId, user_id=userId)


# ---------------------------------------------------------------- terms (Stage 2)

@router.get("/terms", response_model=list[TermOut])
def list_terms(db: Session = Depends(get_db)) -> list[TermOut]:
    return academic_service.list_terms(db)


@router.post("/terms", response_model=TermOut, status_code=status.HTTP_201_CREATED)
def create_term(data: TermIn, db: Session = Depends(get_db)) -> TermOut:
    """409 err.termExists."""
    return academic_service.create_term(db, data)


@router.put("/terms/{term_id}/current", response_model=TermOut)
def make_term_current(term_id: int = Path(gt=0), db: Session = Depends(get_db)) -> TermOut:
    """Grades are given and changed only in the current term. 404 err.termNotFound."""
    return academic_service.set_current_term(db, term_id)
