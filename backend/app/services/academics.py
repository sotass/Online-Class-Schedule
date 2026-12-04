"""Academic records: terms, student profiles, grades, GPA (database layer).

Business rules checked here, on top of the database constraints:

* academic profiles exist only for accounts with the *student* role;
* a teacher grades only courses assigned to them, and only students who are
  registered in that course;
* grades are given and changed only in the current term;
* one grade per student, course and term (a second POST is a 409 -> use PUT);
* GPA / earned credits are always computed here (app.grading), never sent
  by a client;
* demo records (seed_demo_academic) are always reported with isDemo = true.
"""

from __future__ import annotations

from datetime import date
from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.errors import ApiError
from app.grading import Graded, compute_gpa, points, is_passing, progress_percent, season_for_month, term_sort_key
from app.models import AcademicTerm, Course, Grade, Registration, StudentProfile, User
from app.roles import Role
from app.schemas import (
    AcademicProfileIn,
    AcademicProfileOut,
    AcademicSummaryOut,
    GradeCourse,
    GradeOut,
    LocalizedText,
    MyGradesOut,
    PersonRef,
    StudentRef,
    TeacherCourseStudents,
    TeacherGradeOut,
    TeacherStudentRow,
    TeacherStudentsOut,
    TermIn,
    TermOut,
    TermSummary,
)
from app.services.catalog import natural_code_key


# ---------------------------------------------------------------- terms

def term_out(term: AcademicTerm) -> TermOut:
    return TermOut(id=term.id, year=term.year, season=term.season, isCurrent=bool(term.is_current))


def current_term(db: Session) -> Optional[AcademicTerm]:
    return db.scalar(select(AcademicTerm).where(AcademicTerm.is_current.is_(True)))


def get_or_create_term(db: Session, year: int, season: str) -> AcademicTerm:
    term = db.scalar(select(AcademicTerm).where(AcademicTerm.year == year, AcademicTerm.season == season))
    if term is None:
        term = AcademicTerm(year=year, season=season, is_current=False)
        db.add(term)
        db.flush()
    return term


def ensure_current_term(db: Session, today: Optional[date] = None) -> AcademicTerm:
    """Return the current term; if there is none, make the term of ``today`` current."""
    term = current_term(db)
    if term is not None:
        return term
    today = today or date.today()
    try:
        term = get_or_create_term(db, today.year, season_for_month(today.month))
        term.is_current = True
        db.commit()
    except IntegrityError:
        # Two requests created the first term at the same moment (e.g. the very
        # first enrollments run in parallel): the other one won, use its term.
        db.rollback()
        term = current_term(db)
        if term is None:
            raise
    return term


def list_terms(db: Session) -> list[TermOut]:
    terms = sorted(db.scalars(select(AcademicTerm)), key=lambda t: term_sort_key(t.year, t.season))
    return [term_out(t) for t in terms]


def _make_current(db: Session, term: AcademicTerm) -> None:
    # two steps, so the "one current term" unique index is never violated
    db.execute(update(AcademicTerm).where(AcademicTerm.id != term.id).values(is_current=False))
    db.flush()
    term.is_current = True


def create_term(db: Session, data: TermIn) -> TermOut:
    exists = db.scalar(select(AcademicTerm.id).where(AcademicTerm.year == data.year,
                                                     AcademicTerm.season == data.season))
    if exists is not None:
        raise ApiError(409, "err.termExists", {"year": data.year, "season": data.season})
    term = AcademicTerm(year=data.year, season=data.season, is_current=False)
    db.add(term)
    db.flush()
    if data.isCurrent:
        _make_current(db, term)
    db.commit()
    return term_out(term)


def set_current_term(db: Session, term_id: int) -> TermOut:
    term = db.get(AcademicTerm, term_id)
    if term is None:
        raise ApiError(404, "err.termNotFound", {"id": term_id})
    _make_current(db, term)
    db.commit()
    return term_out(term)


# ---------------------------------------------------------------- profiles

def _localized(en: Optional[str], ru: Optional[str], kk: Optional[str]) -> Optional[LocalizedText]:
    if en is None:
        return None
    return LocalizedText(en=en, ru=ru or en, kk=kk or en)


def profile_out(profile: StudentProfile) -> AcademicProfileOut:
    user = profile.user
    return AcademicProfileOut(
        userId=user.id,
        name=user.name,
        studentId=user.student_id,
        email=user.email,
        faculty=_localized(profile.faculty_en, profile.faculty_ru, profile.faculty_kk),
        specialty=_localized(profile.specialty_en, profile.specialty_ru, profile.specialty_kk),
        department=_localized(profile.department_en, profile.department_ru, profile.department_kk),
        degree=profile.degree,
        studyYear=profile.study_year,
        programYears=profile.program_years,
        enrollmentYear=profile.enrollment_year,
        academicStatus=profile.academic_status,
        requiredCredits=profile.required_credits,
        isDemo=bool(profile.is_demo),
        updatedAt=profile.updated_at,
    )


def _student(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise ApiError(404, "err.studentNotFound", {"id": user_id})
    if user.role is not Role.STUDENT:
        raise ApiError(409, "err.notStudent", {"id": user_id})
    return user


def get_profile(db: Session, user_id: int) -> AcademicProfileOut:
    profile = db.get(StudentProfile, user_id)
    if profile is None:
        raise ApiError(404, "err.profileNotFound")
    return profile_out(profile)


def list_profiles(db: Session) -> list[AcademicProfileOut]:
    profiles = db.scalars(select(StudentProfile).options(selectinload(StudentProfile.user))
                          .order_by(StudentProfile.user_id))
    return [profile_out(p) for p in profiles]


def save_profile(db: Session, user_id: int, data: AcademicProfileIn, is_demo: bool = False
                 ) -> tuple[AcademicProfileOut, bool]:
    """Create or fully replace a profile. Returns (profile, created)."""
    _student(db, user_id)
    profile = db.get(StudentProfile, user_id)
    created = profile is None
    if created:
        profile = StudentProfile(user_id=user_id)
        db.add(profile)
    profile.faculty_en, profile.faculty_ru, profile.faculty_kk = data.faculty.en, data.faculty.ru, data.faculty.kk
    profile.specialty_en, profile.specialty_ru, profile.specialty_kk = (
        data.specialty.en, data.specialty.ru, data.specialty.kk)
    if data.department is None:
        profile.department_en = profile.department_ru = profile.department_kk = None
    else:
        profile.department_en, profile.department_ru, profile.department_kk = (
            data.department.en, data.department.ru, data.department.kk)
    profile.degree = data.degree
    profile.study_year = data.studyYear
    profile.program_years = data.programYears
    profile.enrollment_year = data.enrollmentYear
    profile.academic_status = data.academicStatus
    profile.required_credits = data.requiredCredits
    # an admin edit turns a demo profile into a real one
    profile.is_demo = is_demo
    db.commit()
    db.refresh(profile)
    return profile_out(profile), created


def delete_profile(db: Session, user_id: int) -> None:
    profile = db.get(StudentProfile, user_id)
    if profile is None:
        raise ApiError(404, "err.profileNotFound")
    db.delete(profile)
    db.commit()


# ---------------------------------------------------------------- grades

def grade_out(grade: Grade) -> GradeOut:
    return GradeOut(**_grade_fields(grade))


def _grade_fields(grade: Grade) -> dict:
    return dict(
        id=grade.id,
        term=term_out(grade.term),
        course=GradeCourse(
            id=grade.course_id,
            code=grade.course_code,
            name=LocalizedText(en=grade.course_name_en, ru=grade.course_name_ru, kk=grade.course_name_kk),
            credits=grade.credits,
        ),
        letter=grade.letter,
        points=float(points(grade.letter)),
        passed=is_passing(grade.letter),
        teacher=PersonRef(id=grade.teacher.id, name=grade.teacher.name) if grade.teacher else None,
        source=grade.source,
        isDemo=grade.source == "demo",
        gradedAt=grade.updated_at,
    )


def _student_ref(user: User) -> StudentRef:
    return StudentRef(id=user.id, name=user.name, studentId=user.student_id, email=user.email)


def teacher_grade_out(grade: Grade) -> TeacherGradeOut:
    return TeacherGradeOut(**_grade_fields(grade), student=_student_ref(grade.student))


def _student_grades(db: Session, user_id: int) -> list[Grade]:
    grades = db.scalars(
        select(Grade).where(Grade.student_id == user_id)
        .options(selectinload(Grade.term), selectinload(Grade.teacher))
    )
    return sorted(grades, key=lambda g: (term_sort_key(g.term.year, g.term.season),
                                         natural_code_key(g.course_code)))


def my_grades(db: Session, user_id: int) -> MyGradesOut:
    grades = [grade_out(g) for g in _student_grades(db, user_id)]
    return MyGradesOut(grades=grades, count=len(grades))


def academic_summary(db: Session, user_id: int) -> AcademicSummaryOut:
    grades = _student_grades(db, user_id)
    total = compute_gpa(Graded(g.letter, g.credits) for g in grades)

    by_term: dict[int, list[Grade]] = {}
    for g in grades:
        by_term.setdefault(g.term_id, []).append(g)
    terms = []
    for term_grades in by_term.values():       # already chronological
        result = compute_gpa(Graded(g.letter, g.credits) for g in term_grades)
        terms.append(TermSummary(term=term_out(term_grades[0].term), gpa=result.gpa,
                                 gradedCredits=result.graded_credits,
                                 earnedCredits=result.earned_credits, courses=result.courses))

    current = current_term(db)
    current_gpa = None
    graded_now: set[int] = set()
    if current is not None:
        now = [g for g in grades if g.term_id == current.id]
        current_gpa = compute_gpa(Graded(g.letter, g.credits) for g in now).gpa
        graded_now = {g.course_id for g in now if g.course_id is not None}

    registered = db.scalars(
        select(Course).join(Registration, Registration.course_id == Course.id)
        .where(Registration.user_id == user_id, Registration.term_id == current.id)
    ).all() if current is not None else []
    in_progress = [c for c in registered if c.id not in graded_now]

    profile = db.get(StudentProfile, user_id)
    required = profile.required_credits if profile else None
    return AcademicSummaryOut(
        gpa=total.gpa,
        gradedCredits=total.graded_credits,
        earnedCredits=total.earned_credits,
        requiredCredits=required,
        progressPercent=progress_percent(total.earned_credits, required),
        completedCourses=total.courses - total.failed,
        failedCourses=total.failed,
        currentTerm=term_out(current) if current else None,
        currentTermGpa=current_gpa,
        inProgressCourses=len(in_progress),
        inProgressCredits=sum(c.credits for c in in_progress),
        terms=terms,
        hasDemoData=any(g.source == "demo" for g in grades) or bool(profile and profile.is_demo),
    )


def course_has_grade(db: Session, user_id: int, course_id: int) -> bool:
    return db.scalar(select(Grade.id).where(Grade.student_id == user_id,
                                            Grade.course_id == course_id).limit(1)) is not None


# ---------------------------------------------------------------- teacher

def _own_course(db: Session, teacher: User, course_id: int) -> Course:
    course = db.get(Course, course_id)
    if course is None:
        raise ApiError(404, "err.notFound", {"id": course_id})
    if course.teacher_id != teacher.id:
        raise ApiError(403, "err.notYourCourse", {"code": course.code})
    return course


def _required_current_term(db: Session) -> AcademicTerm:
    term = current_term(db)
    if term is None:
        raise ApiError(409, "err.noCurrentTerm")
    return term


def teacher_students(db: Session, teacher: User, course_id: Optional[int] = None) -> TeacherStudentsOut:
    """Students registered in the teacher's own courses, with their current-term grade."""
    if course_id is not None:
        courses = [_own_course(db, teacher, course_id)]
    else:
        courses = sorted(db.scalars(select(Course).where(Course.teacher_id == teacher.id)),
                         key=lambda c: natural_code_key(c.code))
    term = current_term(db)

    grades: dict[tuple[int, int], Grade] = {}
    if term is not None and courses:
        rows = db.scalars(select(Grade).where(Grade.term_id == term.id,
                                              Grade.course_id.in_([c.id for c in courses]))
                          .options(selectinload(Grade.term), selectinload(Grade.teacher)))
        grades = {(g.course_id, g.student_id): g for g in rows}

    result = []
    for course in courses:
        rows = db.execute(
            select(Registration, User).join(User, User.id == Registration.user_id)
            .where(Registration.course_id == course.id, Registration.term_id == term.id)
            .order_by(User.name, User.id)
        ).all() if term is not None else []
        result.append(TeacherCourseStudents(
            course=GradeCourse(id=course.id, code=course.code,
                               name=LocalizedText(en=course.name_en, ru=course.name_ru, kk=course.name_kk),
                               credits=course.credits),
            students=[TeacherStudentRow(
                student=_student_ref(user),
                registeredAt=registration.created_at,
                grade=grade_out(grades[(course.id, user.id)]) if (course.id, user.id) in grades else None,
            ) for registration, user in rows],
        ))
    return TeacherStudentsOut(term=term_out(term) if term else None, courses=result)


def _copy_course(grade: Grade, course: Course) -> None:
    grade.course_code = course.code
    grade.course_name_en, grade.course_name_ru, grade.course_name_kk = course.name_en, course.name_ru, course.name_kk
    grade.credits = course.credits


def create_grade(db: Session, teacher: User, course_id: int, user_id: int, letter: str) -> TeacherGradeOut:
    course = _own_course(db, teacher, course_id)
    student = db.get(User, user_id)
    if student is None or student.role is not Role.STUDENT:
        raise ApiError(404, "err.studentNotFound", {"id": user_id})
    term = _required_current_term(db)
    registered = db.scalar(select(Registration.id).where(Registration.user_id == user_id,
                                                         Registration.course_id == course.id,
                                                         Registration.term_id == term.id))
    if registered is None:
        raise ApiError(409, "err.notRegistered", {"code": course.code})

    existing = db.scalar(select(Grade).where(Grade.student_id == user_id, Grade.term_id == term.id,
                                             Grade.course_code == course.code))
    if existing is not None:
        raise ApiError(409, "err.gradeExists", {"id": existing.id})

    grade = Grade(student_id=user_id, course_id=course.id, term_id=term.id, teacher_id=teacher.id,
                  letter=letter, source="teacher")
    _copy_course(grade, course)
    db.add(grade)
    try:
        db.commit()
    except IntegrityError:          # the same grade was created at the same moment
        db.rollback()
        raise ApiError(409, "err.gradeExists", {}) from None
    db.refresh(grade)
    return teacher_grade_out(grade)


def update_grade(db: Session, teacher: User, grade_id: int, letter: str) -> TeacherGradeOut:
    grade = db.get(Grade, grade_id)
    if grade is None:
        raise ApiError(404, "err.gradeNotFound", {"id": grade_id})
    course = db.get(Course, grade.course_id) if grade.course_id is not None else None
    if grade.source != "teacher" or course is None or course.teacher_id != teacher.id:
        # someone else's course, a demo record or a deleted course
        raise ApiError(403, "err.notYourCourse", {"code": grade.course_code})
    term = _required_current_term(db)
    if grade.term_id != term.id:
        raise ApiError(409, "err.termClosed", {"code": grade.course_code})

    grade.letter = letter
    grade.teacher_id = teacher.id
    _copy_course(grade, course)
    db.commit()
    db.refresh(grade)
    return teacher_grade_out(grade)
