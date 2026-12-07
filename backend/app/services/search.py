"""Global search over three kinds of data: courses, teachers and students.

One query string is matched (case-insensitive, also for Russian and Kazakh
letters) against:

* courses  - code, instructor, names in en/ru/kk  (same rule as the catalogue);
* teachers - name, department and position in en/ru/kk, office, course codes;
* students - name, e-mail, student ID  (admins only: personal data).

Matching is done in Python, like the catalogue (see services/catalog.py):
SQLite's LOWER()/LIKE ignore case only for ASCII letters.
"""

from __future__ import annotations

from typing import Iterable, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import StaffProfile, User
from app.roles import Role
from app.schemas import LocalizedText, SearchOut, StudentHit, TeacherHit
from app.services import courses as course_service
from app.services.catalog import CourseFilters, filter_and_sort

MAX_PER_KIND = 20


def _norm(query: str) -> str:
    return " ".join(query.split()).lower()


def _hit(query: str, fields: Iterable[Optional[str]]) -> bool:
    return query in " ".join(f for f in fields if f).lower()


def _text(en: Optional[str], ru: Optional[str], kk: Optional[str]) -> Optional[LocalizedText]:
    if not (en or ru or kk):
        return None
    return LocalizedText(en=en or "", ru=ru or "", kk=kk or "")


def search_teachers(db: Session, query: str) -> list[TeacherHit]:
    teachers = db.scalars(
        select(User).where(User.role == Role.TEACHER).options(selectinload(User.courses)).order_by(User.name)
    ).all()
    profiles = {p.user_id: p for p in db.scalars(select(StaffProfile))}
    hits = []
    for teacher in teachers:
        p = profiles.get(teacher.id)
        codes = [c.code for c in teacher.courses]
        fields = [teacher.name, *codes]
        if p is not None:
            fields += [p.department_en, p.department_ru, p.department_kk,
                       p.position_en, p.position_ru, p.position_kk, p.office]
        if _hit(query, fields):
            hits.append(TeacherHit(
                id=teacher.id,
                name=teacher.name,
                department=_text(p.department_en, p.department_ru, p.department_kk) if p else None,
                position=_text(p.position_en, p.position_ru, p.position_kk) if p else None,
                office=p.office if p else None,
                courses=codes,
            ))
    return hits[:MAX_PER_KIND]


def search_students(db: Session, query: str) -> list[StudentHit]:
    students = db.scalars(select(User).where(User.role == Role.STUDENT).order_by(User.name)).all()
    return [
        StudentHit(id=s.id, name=s.name, email=s.email, studentId=s.student_id)
        for s in students
        if _hit(query, [s.name, s.email, s.student_id])
    ][:MAX_PER_KIND]


def search(db: Session, raw_query: str, user: User, lang: str = "en") -> SearchOut:
    query = _norm(raw_query)
    is_admin = user.role is Role.ADMIN
    if not query:
        return SearchOut(query="", courses=[], teachers=[], students=[] if is_admin else None)

    courses = filter_and_sort(course_service.list_courses(db),
                              CourseFilters(term=query, sort_by="code", lang=lang))
    return SearchOut(
        query=query,
        courses=courses[:MAX_PER_KIND],
        teachers=search_teachers(db, query),
        students=search_students(db, query) if is_admin else None,
    )
