"""Student enrollment (database layer).

Every function works on ``user_id`` = the logged-in student taken from the
JWT, so a student can only ever see, create or cancel their own enrollments.

Enrolling is two steps:

1. a friendly pre-check that names the exact problem (already registered,
   no seats, which course clashes);
2. the atomic ``ENROLL_SQL`` insert, which re-checks role, seats and the
   timetable inside SQLite's write lock. If something changed between the
   two steps (another student took the last seat a millisecond earlier),
   nothing is inserted and the pre-check is repeated to report why.
"""

from __future__ import annotations

from typing import NoReturn, Optional

from sqlalchemy import delete, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.errors import ApiError
from app.models import Course, Registration, User, utcnow_naive
from app.roles import Role
from app.schemas import (
    EnrollmentCheck,
    HistoryCourse,
    HistoryTerm,
    LocalizedText,
    MyCourseOut,
    MyRegistrationsOut,
    RegistrationHistoryOut,
)
from app.services.courses import (
    current_term_id,
    get_course,
    seats_left,
    seats_taken,
    seats_taken_for,
    to_out,
)
from app.services.enrollment import ENROLL_SQL, Problem, Slot, decide, sqlite_timestamp


def _slot(course: Course) -> Slot:
    return Slot(
        course_id=course.id,
        code=course.code,
        name={"en": course.name_en, "ru": course.name_ru, "kk": course.name_kk},
        day=course.day,
        start=course.start_time,
        end=course.end_time,
    )


def _my_rows(db: Session, user_id: int) -> list[tuple[Registration, Course]]:
    """My registrations of the CURRENT term (older terms are history)."""
    term_id = current_term_id(db)
    if term_id is None:
        return []
    query = (
        select(Registration, Course)
        .join(Course, Course.id == Registration.course_id)
        .where(Registration.user_id == user_id, Registration.term_id == term_id)
        .order_by(Registration.id)  # registration order, like the original frontend
    )
    return [(row[0], row[1]) for row in db.execute(query)]


def _raise(problem: Problem) -> NoReturn:
    raise ApiError(problem.status, problem.code, problem.params)


def _require_student(db: Session, user_id: int) -> None:
    # The router already allows only students; this keeps the service safe on its own.
    user = db.get(User, user_id)
    if user is None or user.role is not Role.STUDENT:
        raise ApiError(403, "auth.denied")


def _problem(db: Session, user_id: int, course: Course) -> Optional[Problem]:
    rows = _my_rows(db, user_id)
    return decide(
        _slot(course),
        capacity=course.seats,
        seats_taken=seats_taken_for(db, course.id),
        already_registered=any(c.id == course.id for _, c in rows),
        registered=[_slot(c) for _, c in rows],
    )


# ---------------------------------------------------------------- reading

def _my_course(registration: Registration, course: Course, taken: int) -> MyCourseOut:
    return MyCourseOut(**to_out(course, taken).model_dump(), registeredAt=registration.created_at)


def list_my_registrations(db: Session, user_id: int) -> MyRegistrationsOut:
    taken = seats_taken(db)
    rows = sorted(_my_rows(db, user_id), key=lambda row: row[1].id)  # catalogue order, like myCourses()
    courses = [_my_course(reg, course, taken.get(course.id, 0)) for reg, course in rows]
    from app.services.academics import current_term, term_out
    term = current_term(db)
    return MyRegistrationsOut(
        courses=courses,
        count=len(courses),
        totalCredits=sum(c.credits for c in courses),
        term=term_out(term) if term else None,
    )


def registration_history(db: Session, user_id: int) -> RegistrationHistoryOut:
    """My registrations of past (not current) terms, oldest term first."""
    from app.grading import term_sort_key
    from app.services.academics import term_out

    term_id = current_term_id(db)
    query = (
        select(Registration, Course)
        .join(Course, Course.id == Registration.course_id)
        .where(Registration.user_id == user_id)
        .options(selectinload(Registration.term))
    )
    if term_id is not None:
        query = query.where(Registration.term_id != term_id)
    by_term: dict[int, list[tuple[Registration, Course]]] = {}
    for registration, course in db.execute(query):
        by_term.setdefault(registration.term_id, []).append((registration, course))

    terms = []
    for rows in sorted(by_term.values(), key=lambda r: term_sort_key(r[0][0].term.year, r[0][0].term.season)):
        courses = [HistoryCourse(id=c.id, code=c.code, credits=c.credits, registeredAt=r.created_at,
                                 name=LocalizedText(en=c.name_en, ru=c.name_ru, kk=c.name_kk))
                   for r, c in sorted(rows, key=lambda row: row[1].id)]
        terms.append(HistoryTerm(term=term_out(rows[0][0].term), courses=courses,
                                 totalCredits=sum(c.credits for c in courses)))
    return RegistrationHistoryOut(terms=terms)


# ---------------------------------------------------------------- changes

def check_enrollment(db: Session, user_id: int, course_id: int) -> EnrollmentCheck:
    """Dry run: the same checks as enroll(), nothing is saved."""
    _require_student(db, user_id)
    course = get_course(db, course_id)
    problem = _problem(db, user_id, course)
    if problem is not None:
        _raise(problem)
    return EnrollmentCheck(ok=True, seatsLeft=seats_left(course.seats, seats_taken_for(db, course.id)))


def enroll(db: Session, user_id: int, course_id: int) -> MyCourseOut:
    _require_student(db, user_id)
    course = get_course(db, course_id)

    problem = _problem(db, user_id, course)
    if problem is not None:
        _raise(problem)

    # Registrations always belong to the current term; if none exists yet,
    # the term of today's date becomes current (e.g. Fall 2026).
    from app.services.academics import ensure_current_term
    term = ensure_current_term(db)

    try:
        result = db.execute(
            text(ENROLL_SQL),
            {"user_id": user_id, "course_id": course.id, "term_id": term.id,
             "created_at": sqlite_timestamp(utcnow_naive())},
        )
    except IntegrityError:
        # UNIQUE (user_id, course_id, term_id): a parallel request enrolled this student first.
        db.rollback()
        raise ApiError(409, "err.alreadyRegistered") from None

    if result.rowcount != 1:
        # A rule failed at insert time (the state changed after the pre-check).
        db.rollback()
        _raise(_problem(db, user_id, get_course(db, course_id)) or Problem(409, "err.noSeats"))

    db.commit()

    registration = db.scalar(
        select(Registration).where(Registration.user_id == user_id, Registration.course_id == course.id,
                                   Registration.term_id == term.id)
    )
    return _my_course(registration, course, seats_taken_for(db, course.id))


def cancel_enrollment(db: Session, user_id: int, course_id: int) -> None:
    """Remove the student's own registration. Idempotent: cancelling a course
    you are not registered for changes nothing (like the original frontend).
    409 err.gradedCourse if the course already has my final grade."""
    _require_student(db, user_id)
    course = get_course(db, course_id)  # unknown course -> 404 err.notFound
    # Stage 2: a course with a final grade cannot be dropped (the grade would
    # lose its enrollment). Without a grade nothing changes.
    from app.services.academics import course_has_grade
    if course_has_grade(db, user_id, course_id):
        raise ApiError(409, "err.gradedCourse", {"code": course.code})
    term_id = current_term_id(db)
    if term_id is None:
        return  # nothing is active, nothing to cancel
    # Only the current term can be changed; past registrations are history.
    db.execute(
        delete(Registration).where(Registration.user_id == user_id, Registration.course_id == course_id,
                                   Registration.term_id == term_id)
    )
    db.commit()
