"""Stage 3: admin management of accounts and an overview of all registrations.

Rules that protect the data:

* an admin cannot delete their own account or take away their own admin role
  (otherwise the system could be left without any admin);
* a teacher who still teaches courses keeps the teacher role and cannot be
  deleted - reassign the courses first (409 err.teacherHasCourses);
* a student with final grades cannot be deleted or turned into staff:
  the grades are official records (409 err.userHasGrades);
* a student with registrations cannot change role (409 err.userHasRegistrations);
* a teacher who gave grades cannot be deleted (409 err.teacherHasGrades).
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import ApiError
from app.models import AcademicTerm, Course, Grade, Registration, StaffProfile, StudentProfile, User
from app.roles import Role
from app.schemas import AdminRegistrationOut, AdminUserUpdate, GradeCourse, LocalizedText, StudentRef
from app.schemas import normalize_email
from app.security import hash_password
from app.services.courses import current_term_id


def get_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise ApiError(404, "err.userNotFound", {"id": user_id})
    return user


def _count(db: Session, query) -> int:
    return db.scalar(query) or 0


def _courses_taught(db: Session, user_id: int) -> int:
    return _count(db, select(func.count(Course.id)).where(Course.teacher_id == user_id))


def _grades_of(db: Session, user_id: int) -> int:
    return _count(db, select(func.count(Grade.id)).where(Grade.student_id == user_id))


def _registrations_of(db: Session, user_id: int) -> int:
    return _count(db, select(func.count(Registration.id)).where(Registration.user_id == user_id))


def _check_role_change(db: Session, user: User, new_role: Role, admin: User) -> None:
    if new_role is user.role:
        return
    if user.id == admin.id:
        raise ApiError(409, "err.selfRoleChange")
    if user.role is Role.TEACHER and (taught := _courses_taught(db, user.id)):
        raise ApiError(409, "err.teacherHasCourses", {"count": taught})
    if user.role is Role.STUDENT:
        if graded := _grades_of(db, user.id):
            raise ApiError(409, "err.userHasGrades", {"count": graded})
        if registered := _registrations_of(db, user.id):
            raise ApiError(409, "err.userHasRegistrations", {"count": registered})


def update_user(db: Session, user_id: int, data: AdminUserUpdate, admin: User) -> User:
    user = get_user(db, user_id)
    email = normalize_email(data.email)
    other = db.scalar(select(User.id).where(User.email == email, User.id != user.id))
    if other is not None:
        raise ApiError(409, "auth.emailTaken")
    if data.student_id and db.scalar(
            select(User.id).where(User.student_id == data.student_id, User.id != user.id)) is not None:
        raise ApiError(409, "auth.idTaken")
    _check_role_change(db, user, data.role, admin)

    if data.role is not user.role:
        # profiles belong to one role: a former student/teacher loses the old one
        if user.role is Role.STUDENT and (profile := db.get(StudentProfile, user.id)) is not None:
            db.delete(profile)
        if user.role is Role.TEACHER and (staff := db.get(StaffProfile, user.id)) is not None:
            db.delete(staff)

    user.name = data.name
    user.email = email
    user.role = data.role
    user.student_id = data.student_id
    if data.password is not None:
        user.password_hash = hash_password(data.password)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ApiError(409, "auth.emailTaken") from None
    db.refresh(user)
    return user


def delete_user(db: Session, user_id: int, admin: User) -> None:
    user = get_user(db, user_id)
    if user.id == admin.id:
        raise ApiError(409, "err.cannotDeleteSelf")
    if taught := _courses_taught(db, user.id):
        raise ApiError(409, "err.teacherHasCourses", {"count": taught})
    if graded := _grades_of(db, user.id):
        raise ApiError(409, "err.userHasGrades", {"count": graded})
    given = _count(db, select(func.count(Grade.id)).where(Grade.teacher_id == user.id,
                                                          Grade.course_id.is_not(None)))
    if given:
        # grades keep the name of the teacher who gave them
        raise ApiError(409, "err.teacherHasGrades", {"count": given})
    # registrations, profiles, login tokens: ON DELETE CASCADE
    db.delete(user)
    db.commit()


# ---------------------------------------------------------------- registrations overview

def list_registrations(db: Session, *, term_id: Optional[int] = None, course_id: Optional[int] = None,
                       user_id: Optional[int] = None) -> list[AdminRegistrationOut]:
    """All registrations of one term (default: the current term), optionally of one course / student."""
    if term_id is None:
        term_id = current_term_id(db)
        if term_id is None:
            return []
    elif db.get(AcademicTerm, term_id) is None:
        raise ApiError(404, "err.termNotFound", {"id": term_id})

    query = (
        select(Registration, User, Course, AcademicTerm)
        .join(User, User.id == Registration.user_id)
        .join(Course, Course.id == Registration.course_id)
        .join(AcademicTerm, AcademicTerm.id == Registration.term_id)
        .where(Registration.term_id == term_id)
        .order_by(Course.code, User.name, Registration.id)
    )
    if course_id is not None:
        query = query.where(Registration.course_id == course_id)
    if user_id is not None:
        query = query.where(Registration.user_id == user_id)

    from app.services.academics import term_out
    return [
        AdminRegistrationOut(
            id=reg.id,
            term=term_out(term),
            student=StudentRef(id=user.id, name=user.name, studentId=user.student_id, email=user.email),
            course=GradeCourse(id=course.id, code=course.code, credits=course.credits,
                               name=LocalizedText(en=course.name_en, ru=course.name_ru, kk=course.name_kk)),
            registeredAt=reg.created_at,
        )
        for reg, user, course, term in db.execute(query)
    ]
