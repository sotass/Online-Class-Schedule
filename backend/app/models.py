"""Database models.

Datetimes are stored as naive UTC (SQLite has no time-zone type);
always create them with ``utcnow_naive()``.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.grading import ACADEMIC_STATUSES, DEGREES, GRADE_SOURCES, LETTERS, SEASONS
from app.roles import Role
from app.services.catalog import CATEGORIES, DAY_ORDER, ROOM_KINDS


def _sql_in(column: str, values) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


def utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    # University ID. Required for students; optional for teachers/admins.
    # NULLs do not collide with the UNIQUE constraint in SQLite.
    student_id: Mapped[str | None] = mapped_column(String(20), unique=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)  # stored lower-case
    password_hash: Mapped[str] = mapped_column(String(255))  # never the plain password
    role: Mapped[Role] = mapped_column(
        Enum(
            Role,
            name="user_role",
            native_enum=False,
            create_constraint=True,  # CHECK (role IN ('student', 'teacher', 'admin'))
            values_callable=lambda roles: [r.value for r in roles],
            length=20,
        ),
        default=Role.STUDENT,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive)

    # Courses taught by this user (only teachers have any).
    # passive_deletes="all": the ORM never silently detaches courses when a
    # user is deleted - the database's ON DELETE RESTRICT refuses instead.
    courses: Mapped[list[Course]] = relationship(
        back_populates="teacher", passive_deletes="all", order_by="Course.code"
    )

    def __repr__(self) -> str:
        return f"User(id={self.id}, email={self.email!r}, role={self.role.value!r})"


class LoginAttempt(Base):
    """Consecutive failed logins per email (also for emails without an account)."""

    __tablename__ = "login_attempts"

    email: Mapped[str] = mapped_column(String(254), primary_key=True)
    failed_count: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive)


class Course(Base):
    """A course with one fixed weekly meeting, taught by one teacher account."""

    __tablename__ = "courses"
    __table_args__ = (
        CheckConstraint("length(code) BETWEEN 5 AND 10", name="ck_courses_code_length"),
        CheckConstraint(_sql_in("category", CATEGORIES), name="ck_courses_category"),
        CheckConstraint(
            "length(trim(name_en)) > 0 AND length(trim(name_ru)) > 0 AND length(trim(name_kk)) > 0",
            name="ck_courses_names_present",
        ),
        CheckConstraint(
            "length(trim(description_en)) > 0 AND length(trim(description_ru)) > 0 "
            "AND length(trim(description_kk)) > 0",
            name="ck_courses_descriptions_present",
        ),
        CheckConstraint("credits BETWEEN 1 AND 10", name="ck_courses_credits"),
        CheckConstraint(_sql_in("day", DAY_ORDER), name="ck_courses_day"),
        CheckConstraint(
            "start_time GLOB '[0-2][0-9]:[0-5][0-9]' AND end_time GLOB '[0-2][0-9]:[0-5][0-9]'",
            name="ck_courses_time_format",
        ),
        CheckConstraint("start_time < end_time", name="ck_courses_time_order"),
        CheckConstraint(_sql_in("room_kind", ROOM_KINDS), name="ck_courses_room_kind"),
        CheckConstraint("length(room_no) BETWEEN 1 AND 10", name="ck_courses_room_no"),
        CheckConstraint("seats BETWEEN 1 AND 500", name="ck_courses_seats"),
        # Never reuse the id of a deleted course (ids are referenced by the frontend).
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(10), unique=True, index=True)
    category: Mapped[str] = mapped_column(String(20))

    name_en: Mapped[str] = mapped_column(String(200))
    name_ru: Mapped[str] = mapped_column(String(200))
    name_kk: Mapped[str] = mapped_column(String(200))
    description_en: Mapped[str] = mapped_column(Text)
    description_ru: Mapped[str] = mapped_column(Text)
    description_kk: Mapped[str] = mapped_column(Text)

    teacher_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    credits: Mapped[int] = mapped_column(Integer)
    day: Mapped[str] = mapped_column(String(3))
    start_time: Mapped[str] = mapped_column(String(5))  # "HH:MM", as in the frontend
    end_time: Mapped[str] = mapped_column(String(5))
    room_kind: Mapped[str] = mapped_column(String(10))
    room_no: Mapped[str] = mapped_column(String(10))
    seats: Mapped[int] = mapped_column(Integer)          # capacity

    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive, onupdate=utcnow_naive)

    teacher: Mapped[User] = relationship(back_populates="courses")

    def __repr__(self) -> str:
        return f"Course(id={self.id}, code={self.code!r})"


class Registration(Base):
    """A student taking a course in one academic term.

    Stage 3: every registration belongs to a term. Only registrations of the
    CURRENT term are "active" (they take seats, are checked for time
    conflicts and are listed in My Courses). When the admin makes another
    term current, the old registrations stay as history.
    """

    __tablename__ = "registrations"
    __table_args__ = (
        UniqueConstraint("user_id", "course_id", "term_id", name="uq_registrations_user_course_term"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    # RESTRICT: a course with registered students cannot be deleted.
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="RESTRICT"), index=True)
    # RESTRICT: a term that has registrations cannot be deleted.
    term_id: Mapped[int] = mapped_column(ForeignKey("academic_terms.id", ondelete="RESTRICT"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive)

    term: Mapped["AcademicTerm"] = relationship()


class RevokedToken(Base):
    """JWTs invalidated by logout. Rows are deleted once the token would have expired anyway."""

    __tablename__ = "revoked_tokens"

    jti: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime, index=True)


# ======================================================================
# Stage 2: academic records.
# Only NEW tables - users / courses / registrations are unchanged, so
# init_db() (create_all) upgrades an existing kbtu.db without a migration.
# ======================================================================

class AcademicTerm(Base):
    """A semester, e.g. Fall 2026. Exactly one term can be the current one."""

    __tablename__ = "academic_terms"
    __table_args__ = (
        UniqueConstraint("year", "season", name="uq_academic_terms_year_season"),
        CheckConstraint(_sql_in("season", SEASONS), name="ck_academic_terms_season"),
        CheckConstraint("year BETWEEN 1990 AND 2100", name="ck_academic_terms_year"),
        # partial unique index: at most one row with is_current = 1
        Index("uq_academic_terms_one_current", "is_current", unique=True,
              sqlite_where=text("is_current = 1")),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    year: Mapped[int] = mapped_column(Integer)
    season: Mapped[str] = mapped_column(String(10))
    is_current: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive)

    def __repr__(self) -> str:
        return f"AcademicTerm({self.season} {self.year}{', current' if self.is_current else ''})"


class StudentProfile(Base):
    """Academic profile of a student account (1:1 with users, students only)."""

    __tablename__ = "student_profiles"
    __table_args__ = (
        CheckConstraint(_sql_in("degree", DEGREES), name="ck_student_profiles_degree"),
        CheckConstraint(_sql_in("academic_status", ACADEMIC_STATUSES), name="ck_student_profiles_status"),
        CheckConstraint("program_years BETWEEN 1 AND 8", name="ck_student_profiles_program_years"),
        CheckConstraint("study_year BETWEEN 1 AND program_years", name="ck_student_profiles_study_year"),
        CheckConstraint("enrollment_year BETWEEN 1990 AND 2100", name="ck_student_profiles_enrollment_year"),
        CheckConstraint("required_credits IS NULL OR required_credits BETWEEN 1 AND 400",
                        name="ck_student_profiles_required_credits"),
    )

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)

    faculty_en: Mapped[str] = mapped_column(String(200))
    faculty_ru: Mapped[str] = mapped_column(String(200))
    faculty_kk: Mapped[str] = mapped_column(String(200))
    specialty_en: Mapped[str] = mapped_column(String(200))
    specialty_ru: Mapped[str] = mapped_column(String(200))
    specialty_kk: Mapped[str] = mapped_column(String(200))
    department_en: Mapped[str | None] = mapped_column(String(200))
    department_ru: Mapped[str | None] = mapped_column(String(200))
    department_kk: Mapped[str | None] = mapped_column(String(200))

    degree: Mapped[str] = mapped_column(String(20), default="bachelor")
    study_year: Mapped[int] = mapped_column(Integer)
    program_years: Mapped[int] = mapped_column(Integer)
    enrollment_year: Mapped[int] = mapped_column(Integer)
    academic_status: Mapped[str] = mapped_column(String(20), default="active")
    required_credits: Mapped[int | None] = mapped_column(Integer)   # for the degree progress bar

    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)   # created by seed_demo_academic
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive, onupdate=utcnow_naive)

    user: Mapped[User] = relationship()


class Grade(Base):
    """A final grade of a student for a course in a term.

    Linked to the student, the course, the term and the teacher who gave it.
    Course code / name / credits are also copied at grading time, so a
    transcript does not change when a course is edited later. Demo history
    (seed_demo_academic) refers to curriculum courses that are not in the
    catalogue: those rows have course_id/teacher_id NULL and source='demo'.
    """

    __tablename__ = "grades"
    __table_args__ = (
        UniqueConstraint("student_id", "term_id", "course_code", name="uq_grades_student_term_course"),
        CheckConstraint(_sql_in("letter", LETTERS), name="ck_grades_letter"),
        CheckConstraint(_sql_in("source", GRADE_SOURCES), name="ck_grades_source"),
        CheckConstraint("credits BETWEEN 1 AND 10", name="ck_grades_credits"),
        CheckConstraint("source = 'demo' OR teacher_id IS NOT NULL OR course_id IS NULL",
                        name="ck_grades_teacher_for_real_grades"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    course_id: Mapped[int | None] = mapped_column(ForeignKey("courses.id", ondelete="SET NULL"), index=True)
    term_id: Mapped[int] = mapped_column(ForeignKey("academic_terms.id", ondelete="RESTRICT"), index=True)
    teacher_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)

    letter: Mapped[str] = mapped_column(String(2))
    course_code: Mapped[str] = mapped_column(String(10))
    course_name_en: Mapped[str] = mapped_column(String(200))
    course_name_ru: Mapped[str] = mapped_column(String(200))
    course_name_kk: Mapped[str] = mapped_column(String(200))
    credits: Mapped[int] = mapped_column(Integer)
    source: Mapped[str] = mapped_column(String(10), default="teacher")

    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive, onupdate=utcnow_naive)

    student: Mapped[User] = relationship(foreign_keys=[student_id])
    teacher: Mapped[User | None] = relationship(foreign_keys=[teacher_id])
    course: Mapped[Course | None] = relationship()
    term: Mapped[AcademicTerm] = relationship()


# ======================================================================
# Stage 3: staff profile of a teacher (department, position).
# A NEW table again, so create_all adds it to an existing kbtu.db.
# ======================================================================

class StaffProfile(Base):
    """Work profile of a teacher account (1:1 with users, teachers only)."""

    __tablename__ = "staff_profiles"
    __table_args__ = (
        CheckConstraint("office IS NULL OR length(office) BETWEEN 1 AND 50", name="ck_staff_profiles_office"),
    )

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)

    faculty_en: Mapped[str | None] = mapped_column(String(200))
    faculty_ru: Mapped[str | None] = mapped_column(String(200))
    faculty_kk: Mapped[str | None] = mapped_column(String(200))
    department_en: Mapped[str] = mapped_column(String(200))
    department_ru: Mapped[str] = mapped_column(String(200))
    department_kk: Mapped[str] = mapped_column(String(200))
    position_en: Mapped[str] = mapped_column(String(200))
    position_ru: Mapped[str] = mapped_column(String(200))
    position_kk: Mapped[str] = mapped_column(String(200))
    office: Mapped[str | None] = mapped_column(String(50))   # e.g. "room 412"

    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)   # created by seed_demo_academic
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive, onupdate=utcnow_naive)

    user: Mapped[User] = relationship()
