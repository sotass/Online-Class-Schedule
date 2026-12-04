"""Stage 3: staff profiles of teachers (faculty, department, position, office).

Admins create and change them; a teacher reads only their own profile.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.errors import ApiError
from app.models import StaffProfile, User
from app.roles import Role
from app.schemas import LocalizedNameIn, LocalizedText, StaffProfileIn, StaffProfileOut


def _localized(en: Optional[str], ru: Optional[str], kk: Optional[str]) -> Optional[LocalizedText]:
    if en is None and ru is None and kk is None:
        return None
    return LocalizedText(en=en or "", ru=ru or "", kk=kk or "")


def staff_out(profile: StaffProfile) -> StaffProfileOut:
    user = profile.user
    return StaffProfileOut(
        userId=user.id,
        name=user.name,
        email=user.email,
        faculty=_localized(profile.faculty_en, profile.faculty_ru, profile.faculty_kk),
        department=LocalizedText(en=profile.department_en, ru=profile.department_ru, kk=profile.department_kk),
        position=LocalizedText(en=profile.position_en, ru=profile.position_ru, kk=profile.position_kk),
        office=profile.office,
        isDemo=bool(profile.is_demo),
        updatedAt=profile.updated_at,
    )


def _teacher(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise ApiError(404, "err.userNotFound", {"id": user_id})
    if user.role is not Role.TEACHER:
        raise ApiError(409, "err.notTeacher", {"id": user_id})
    return user


def get_staff_profile(db: Session, user_id: int) -> StaffProfileOut:
    _teacher(db, user_id)
    profile = db.get(StaffProfile, user_id)
    if profile is None:
        raise ApiError(404, "err.profileNotFound", {"id": user_id})
    return staff_out(profile)


def list_staff_profiles(db: Session) -> list[StaffProfileOut]:
    rows = db.scalars(select(StaffProfile).options(selectinload(StaffProfile.user)))
    return [staff_out(p) for p in sorted(rows, key=lambda p: (p.user.name, p.user_id))]


def _set(profile: StaffProfile, prefix: str, value: Optional[LocalizedNameIn]) -> None:
    for lang in ("en", "ru", "kk"):
        setattr(profile, f"{prefix}_{lang}", getattr(value, lang) if value is not None else None)


def save_staff_profile(db: Session, user_id: int, data: StaffProfileIn, is_demo: bool = False
                       ) -> tuple[StaffProfileOut, bool]:
    """Create or fully replace a teacher's profile. Returns (profile, created)."""
    _teacher(db, user_id)
    profile = db.get(StaffProfile, user_id)
    created = profile is None
    if created:
        profile = StaffProfile(user_id=user_id)
        db.add(profile)
    _set(profile, "faculty", data.faculty)
    _set(profile, "department", data.department)
    _set(profile, "position", data.position)
    profile.office = data.office
    profile.is_demo = is_demo          # an admin edit turns a demo profile into a real one
    db.commit()
    db.refresh(profile)
    return staff_out(profile), created


def delete_staff_profile(db: Session, user_id: int) -> None:
    _teacher(db, user_id)
    profile = db.get(StaffProfile, user_id)
    if profile is not None:
        db.delete(profile)
        db.commit()
