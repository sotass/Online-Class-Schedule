"""DEMONSTRATION academic data - NOT real grades.

    python -m app.seed_demo_academic

Run it only on a demo / test database, after ``python -m app.seed``.
It is never run automatically and the API serves nothing invented on its own:
everything created here is flagged, and the API reports it with
``isDemo: true`` (profiles) and ``source: "demo"`` (grades), so the frontend
labels it as demo data.

Source: the "Demo Accounts" of the previous frontend version
(js/auth.js DEMO_USERS and js/student.js DEMO_ACADEMIC / DEMO_CURRICULUM).

What it does (idempotent - safe to run again):
* creates the 5 missing demo student accounts (password ``student123``);
  existing accounts (e.g. student@kbtu.kz) are reused, never duplicated;
* creates a demo academic profile for the 6 demo students - a profile that
  already exists and is NOT a demo profile (set by an admin) is left alone;
* creates past terms and the demo transcript (grades with source="demo").
  The curriculum courses (CSCI1101 ...) are not in the 21-course catalogue,
  so these grades have no course_id / teacher_id; code, name and credits are
  stored on the grade itself.
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import SessionLocal, close_db, init_db
from app.models import Course, Grade, StaffProfile, StudentProfile, User
from app.roles import Role
from app.schemas import AcademicProfileIn, StaffProfileIn
from app.services.academics import ensure_current_term, get_or_create_term, save_profile
from app.services.auth import create_user
from app.services.staff import save_staff_profile

DEMO_PASSWORD = "student123"

# js/auth.js DEMO_USERS (students only; student@kbtu.kz already exists via app.seed)
DEMO_STUDENTS = [
    {"name": "Aruzhan Sadvakassova", "student_id": "23B031118", "email": "a.sadvakassova@kbtu.kz"},
    {"name": "Madina Zhaksybekova", "student_id": "24B031312", "email": "m.zhaksybekova@kbtu.kz"},
    {"name": "Alina Kim", "student_id": "24B061233", "email": "a.kim@kbtu.kz"},
    {"name": "Dias Omarov", "student_id": "25B061204", "email": "d.omarov@kbtu.kz"},
    {"name": "Arman Tleuov", "student_id": "26B061007", "email": "a.tleuov@kbtu.kz"},
]

FACULTY_IT = {
    "en": "School of Information Technology and Engineering",
    "ru": "Школа информационных технологий и инженерии",
    "kk": "Ақпараттық технологиялар және инженерия мектебі",
}
SPEC_IS = {"en": "Information Systems", "ru": "Информационные системы", "kk": "Ақпараттық жүйелер"}
SPEC_SE = {"en": "Software Engineering", "ru": "Программная инженерия", "kk": "Бағдарламалық инженерия"}
# departments as in js/student.js DEMO_STAFF
DEPT = {
    "IS": {"en": "Department of Information Systems", "ru": "Кафедра информационных систем",
           "kk": "Ақпараттық жүйелер кафедрасы"},
    "SE": {"en": "Department of Computer Science", "ru": "Кафедра компьютерных наук",
           "kk": "Информатика кафедрасы"},
}
PROGRAM_YEARS = 4          # js/student.js STUDY_YEARS
REQUIRED_CREDITS = 130     # js/student.js DEGREE_CREDITS ("demo value")


def _c(code, en, ru, kk, credits):
    return {"code": code, "en": en, "ru": ru, "kk": kk, "credits": credits}


# js/student.js DEMO_CURRICULUM: 6 semesters x 5 courses
CURRICULUM = [
    [
        _c("CSCI1101", "Programming Principles I", "Принципы программирования I", "Бағдарламалау принциптері I", 5),
        _c("HIST1101", "History of Kazakhstan", "История Казахстана", "Қазақстан тарихы", 3),
        _c("LANG1101", "Academic English I", "Академический английский I", "Академиялық ағылшын тілі I", 3),
        _c("MATH1101", "Mathematical Analysis I", "Математический анализ I", "Математикалық талдау I", 5),
        _c("PHED1101", "Physical Education I", "Физическая культура I", "Дене шынықтыру I", 2),
    ],
    [
        _c("CSCI1102", "Programming Principles II", "Принципы программирования II", "Бағдарламалау принциптері II", 5),
        _c("MATH1102", "Mathematical Analysis II", "Математический анализ II", "Математикалық талдау II", 5),
        _c("LANG1102", "Academic English II", "Академический английский II", "Академиялық ағылшын тілі II", 3),
        _c("PHIL1101", "Philosophy", "Философия", "Философия", 3),
        _c("PHED1102", "Physical Education II", "Физическая культура II", "Дене шынықтыру II", 2),
    ],
    [
        _c("CSCI2101", "Object-Oriented Programming", "Объектно-ориентированное программирование",
           "Объектіге бағытталған бағдарламалау", 5),
        _c("MATH2101", "Probability Theory", "Теория вероятностей", "Ықтималдықтар теориясы", 4),
        _c("CSCI2102", "Computer Architecture", "Архитектура компьютеров", "Компьютер архитектурасы", 4),
        _c("LANG2101", "Professional Kazakh", "Профессиональный казахский язык", "Кәсіби қазақ тілі", 3),
        _c("ECOL1101", "Ecology and Life Safety", "Экология и безопасность жизнедеятельности",
           "Экология және өмір қауіпсіздігі", 2),
    ],
    [
        _c("CSCI2103", "Digital Logic Design", "Цифровая логика", "Цифрлық логика", 4),
        _c("LANG2102", "Technical Writing", "Техническое письмо", "Техникалық жазу", 3),
        _c("ECON1101", "Economics for Engineers", "Экономика для инженеров", "Инженерлерге арналған экономика", 3),
        _c("CSCI2104", "Software Engineering Basics", "Основы программной инженерии",
           "Бағдарламалық инженерия негіздері", 5),
        _c("CSCI2105", "Information Security Basics", "Основы информационной безопасности",
           "Ақпараттық қауіпсіздік негіздері", 3),
    ],
    [
        _c("CSCI3101", "Databases", "Базы данных", "Деректер қорлары", 5),
        _c("CSCI3102", "Operating Systems", "Операционные системы", "Операциялық жүйелер", 4),
        _c("MATH3101", "Discrete Mathematics", "Дискретная математика", "Дискретті математика", 4),
        _c("CSCI3103", "Computer Networks", "Компьютерные сети", "Компьютерлік желілер", 4),
        _c("LANG3101", "Business English", "Деловой английский", "Іскерлік ағылшын тілі", 3),
    ],
    [
        _c("CSCI3104", "Web Development", "Веб-разработка", "Веб-әзірлеу", 5),
        _c("CSCI3105", "Algorithms and Complexity", "Алгоритмы и сложность", "Алгоритмдер және күрделілік", 5),
        _c("CSCI3106", "Human-Computer Interaction", "Взаимодействие человека и компьютера",
           "Адам мен компьютер өзара әрекеті", 3),
        _c("STAT3101", "Statistics for Data Analysis", "Статистика для анализа данных",
           "Деректерді талдауға арналған статистика", 4),
        _c("ECON3101", "Entrepreneurship", "Предпринимательство", "Кәсіпкерлік", 3),
    ],
]

# js/student.js DEMO_ACADEMIC: specialty, admission year, year of study, grades per semester
DEMO_ACADEMIC = {
    "student@kbtu.kz": ("IS", 2024, 3, [
        ["A-", "A", "B+", "B", "A"],
        ["A", "B+", "A-", "B", "A"],
        ["A", "B+", "B", "A-", "A"],
        ["B+", "A", "B", "A-", "B+"],
    ]),
    "a.sadvakassova@kbtu.kz": ("IS", 2023, 4, [
        ["A", "A", "A-", "A", "A"],
        ["A", "A-", "A", "A", "A"],
        ["A", "A", "A-", "A", "A"],
        ["A-", "A", "A", "A", "A-"],
        ["A", "A-", "A", "B+", "A"],
        ["A", "A", "A-", "A", "A"],
    ]),
    "m.zhaksybekova@kbtu.kz": ("IS", 2024, 3, [
        ["B", "A-", "B", "C+", "A"],
        ["B-", "C", "B", "B", "A-"],
        ["C+", "F", "C", "B", "A"],
        ["B", "B+", "C+", "B-", "B"],
    ]),
    "a.kim@kbtu.kz": ("SE", 2024, 3, [
        ["B+", "B", "B+", "B", "A"],
        ["B", "B+", "B", "B-", "A"],
        ["B+", "B", "B+", "B", "A-"],
        ["B", "B+", "B", "B+", "B"],
    ]),
    "d.omarov@kbtu.kz": ("SE", 2025, 2, [
        ["A-", "A", "B+", "A-", "A"],
        ["A", "B+", "A", "A-", "A"],
    ]),
    "a.tleuov@kbtu.kz": ("SE", 2026, 1, []),
}


def semester_term(admission: int, index: int) -> tuple[int, str]:
    """Semester 0 = Fall of the admission year, 1 = Spring of the next year, ..."""
    return admission + index // 2 + index % 2, ("fall" if index % 2 == 0 else "spring")


def seed_demo_students(db: Session) -> list[str]:
    created = []
    for demo in DEMO_STUDENTS:
        if db.scalar(select(User.id).where(User.email == demo["email"])) is None:
            create_user(db, name=demo["name"], email=demo["email"], password=DEMO_PASSWORD,
                        role=Role.STUDENT, student_id=demo["student_id"])
            created.append(demo["email"])
    return created


def seed_demo_profiles_and_grades(db: Session) -> dict[str, list[str]]:
    profiles, skipped, grades = [], [], 0
    for email, (spec, admission, year, rows) in DEMO_ACADEMIC.items():
        user = db.scalar(select(User).where(User.email == email))
        if user is None or user.role is not Role.STUDENT:
            skipped.append(email)
            continue

        existing = db.get(StudentProfile, user.id)
        if existing is not None and not existing.is_demo:
            skipped.append(email)          # a real profile set by an admin: keep it
            continue
        if existing is None:
            save_profile(db, user.id, AcademicProfileIn(
                faculty=FACULTY_IT,
                specialty=SPEC_IS if spec == "IS" else SPEC_SE,
                department=DEPT[spec],
                degree="bachelor",
                studyYear=year,
                programYears=PROGRAM_YEARS,
                enrollmentYear=admission,
                academicStatus="active",
                requiredCredits=REQUIRED_CREDITS,
            ), is_demo=True)
            profiles.append(email)

        for index, letters in enumerate(rows):
            term_year, season = semester_term(admission, index)
            term = get_or_create_term(db, term_year, season)
            for course, letter in zip(CURRICULUM[index], letters):
                exists = db.scalar(select(Grade.id).where(Grade.student_id == user.id, Grade.term_id == term.id,
                                                          Grade.course_code == course["code"]))
                if exists is not None:
                    continue
                db.add(Grade(student_id=user.id, course_id=None, term_id=term.id, teacher_id=None,
                             letter=letter, course_code=course["code"], course_name_en=course["en"],
                             course_name_ru=course["ru"], course_name_kk=course["kk"],
                             credits=course["credits"], source="demo"))
                grades += 1
        db.commit()
    return {"profiles": profiles, "skipped": skipped, "grades": [str(grades)]}


# Stage 3: demo staff profiles - department by the category of the teacher's courses.
STAFF_DEPARTMENTS = {
    "cs": {"en": "Department of Computer Science", "ru": "Кафедра компьютерных наук", "kk": "Информатика кафедрасы"},
    "math": {"en": "Department of Mathematics", "ru": "Кафедра математики", "kk": "Математика кафедрасы"},
    "languages": {"en": "Department of Languages", "ru": "Кафедра языков", "kk": "Тілдер кафедрасы"},
    "physics": {"en": "Department of Physics", "ru": "Кафедра физики", "kk": "Физика кафедрасы"},
    "economics": {"en": "Department of Economics", "ru": "Кафедра экономики", "kk": "Экономика кафедрасы"},
    "design": {"en": "Department of Design", "ru": "Кафедра дизайна", "kk": "Дизайн кафедрасы"},
}
STAFF_POSITION = {"en": "Senior Lecturer", "ru": "Старший преподаватель", "kk": "Аға оқытушы"}


def seed_demo_staff_profiles(db: Session) -> list[str]:
    """A demo staff profile for every teacher with courses (a real profile set by an admin is kept)."""
    created = []
    teachers = db.scalars(select(User).where(User.role == Role.TEACHER).order_by(User.id))
    for teacher in teachers:
        existing = db.get(StaffProfile, teacher.id)
        if existing is not None:
            # Older demo data stored "room 305"; keep only the number so it reads well in every language.
            if existing.is_demo and existing.office and existing.office.startswith("room "):
                existing.office = existing.office.removeprefix("room ")
                db.commit()
            continue
        course = db.scalar(select(Course).where(Course.teacher_id == teacher.id).order_by(Course.code))
        if course is None:
            continue
        save_staff_profile(db, teacher.id, StaffProfileIn(
            faculty=FACULTY_IT, department=STAFF_DEPARTMENTS[course.category], position=STAFF_POSITION,
            office=course.room_no if course.room_kind == "room" else None,
        ), is_demo=True)
        created.append(teacher.email)
    return created


def seed_demo_academic(db: Session, today: date | None = None) -> dict[str, list[str]]:
    term = ensure_current_term(db, today)
    result = {"students": seed_demo_students(db)}
    result.update(seed_demo_profiles_and_grades(db))
    result["staff_profiles"] = seed_demo_staff_profiles(db)
    result["current_term"] = [f"{term.season} {term.year}"]
    return result


def main() -> None:
    init_db()
    try:
        with SessionLocal() as db:
            result = seed_demo_academic(db)
    finally:
        close_db()
    print("DEMO academic data (not real grades):")
    print(f"  current term: {result['current_term'][0]}")
    print(f"  new demo students: {len(result['students'])}, demo profiles: {len(result['profiles'])}, "
          f"demo grades: {result['grades'][0]}, demo staff profiles: {len(result['staff_profiles'])}")
    if result["skipped"]:
        print(f"  skipped (missing account or real profile): {', '.join(result['skipped'])}")


if __name__ == "__main__":
    main()
