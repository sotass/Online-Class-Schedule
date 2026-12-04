"""Stage 3: every registration belongs to an academic term.

Only the current term is "active": it takes seats, is checked for time
conflicts and is shown in My Courses. When the admin makes another term
current, older registrations become history (GET /api/me/registrations/history).
"""

from datetime import date

import pytest

CS101_TEACHER = "john.smith@kbtu.kz"


def err(response):
    return response.json()["detail"]["code"]


@pytest.fixture()
def fall_2026(seeded):
    from app.services.academics import ensure_current_term

    return ensure_current_term(seeded, date(2026, 11, 27))


@pytest.fixture()
def course_id(seeded):
    from sqlalchemy import select

    from app.models import Course

    return lambda code: seeded.scalar(select(Course.id).where(Course.code == code))


@pytest.fixture()
def student(seeded, make_student, headers_for):
    user = make_student()
    return user, headers_for(user)


def enroll(client, headers, cid):
    return client.post("/api/me/registrations", json={"courseId": cid}, headers=headers)


def new_current_term(client, as_role, year=2027, season="spring"):
    response = client.post("/api/admin/terms", json={"year": year, "season": season, "isCurrent": True},
                           headers=as_role("admin"))
    assert response.status_code == 201, response.text
    return response.json()


def seats_left(client, headers, cid):
    return client.get(f"/api/courses/{cid}", headers=headers).json()["seatsLeft"]


# ------------------------------------------------------------- enrolling

def test_first_enrollment_makes_todays_term_current(client, seeded, student, course_id):
    _, headers = student
    assert client.get("/api/me/registrations", headers=headers).json()["term"] is None

    assert enroll(client, headers, course_id("CS101")).status_code == 201

    term = client.get("/api/me/registrations", headers=headers).json()["term"]
    assert term["isCurrent"] is True and term["year"] == date.today().year


def test_my_courses_show_the_current_term(client, fall_2026, student, course_id):
    _, headers = student
    enroll(client, headers, course_id("CS101"))

    mine = client.get("/api/me/registrations", headers=headers).json()
    assert mine["term"] == {"id": fall_2026.id, "year": 2026, "season": "fall", "isCurrent": True}
    assert [c["code"] for c in mine["courses"]] == ["CS101"]


def test_registration_row_stores_the_term(client, seeded, fall_2026, student, course_id):
    from sqlalchemy import select

    from app.models import Registration

    user, headers = student
    enroll(client, headers, course_id("CS101"))

    assert seeded.scalar(select(Registration.term_id).where(Registration.user_id == user.id)) == fall_2026.id


# ------------------------------------------------------------- new term

def test_new_term_starts_with_empty_my_courses(client, fall_2026, student, course_id, as_role):
    _, headers = student
    enroll(client, headers, course_id("CS101"))

    new_current_term(client, as_role)

    mine = client.get("/api/me/registrations", headers=headers).json()
    assert mine["courses"] == [] and mine["count"] == 0 and mine["totalCredits"] == 0
    assert (mine["term"]["year"], mine["term"]["season"]) == (2027, "spring")


def test_old_registrations_move_to_history(client, fall_2026, student, course_id, as_role):
    _, headers = student
    enroll(client, headers, course_id("CS101"))
    enroll(client, headers, course_id("MATH101"))
    assert client.get("/api/me/registrations/history", headers=headers).json() == {"terms": []}

    new_current_term(client, as_role)

    history = client.get("/api/me/registrations/history", headers=headers).json()["terms"]
    assert len(history) == 1
    assert history[0]["term"]["id"] == fall_2026.id and history[0]["term"]["isCurrent"] is False
    assert [c["code"] for c in history[0]["courses"]] == ["CS101", "MATH101"]
    assert history[0]["totalCredits"] == sum(c["credits"] for c in history[0]["courses"])


def test_history_is_ordered_oldest_term_first(client, fall_2026, student, course_id, as_role):
    _, headers = student
    enroll(client, headers, course_id("CS101"))
    new_current_term(client, as_role, 2027, "spring")
    enroll(client, headers, course_id("MATH101"))
    new_current_term(client, as_role, 2027, "fall")

    history = client.get("/api/me/registrations/history", headers=headers).json()["terms"]
    assert [(t["term"]["year"], t["term"]["season"]) for t in history] == [(2026, "fall"), (2027, "spring")]


def test_old_registrations_free_their_seats(client, fall_2026, student, course_id, as_role):
    _, headers = student
    cid = course_id("CS101")
    before = seats_left(client, headers, cid)
    enroll(client, headers, cid)
    assert seats_left(client, headers, cid) == before - 1

    new_current_term(client, as_role)

    assert seats_left(client, headers, cid) == before


def test_the_same_course_can_be_taken_again_in_a_new_term(client, fall_2026, student, course_id, as_role):
    _, headers = student
    cid = course_id("CS101")
    enroll(client, headers, cid)
    assert err(enroll(client, headers, cid)) == "err.alreadyRegistered"

    new_current_term(client, as_role)

    assert enroll(client, headers, cid).status_code == 201


def test_past_courses_do_not_cause_time_conflicts(client, fall_2026, student, course_id, as_role, seeded):
    from sqlalchemy import select

    from app.models import Course

    _, headers = student
    cs101 = seeded.scalar(select(Course).where(Course.code == "CS101"))
    # put MATH101 at the same time as CS101 (directly in the database, for this test only)
    math = seeded.scalar(select(Course).where(Course.code == "MATH101"))
    math.day, math.start_time, math.end_time = cs101.day, cs101.start_time, cs101.end_time
    seeded.commit()
    enroll(client, headers, cs101.id)
    assert err(enroll(client, headers, math.id)) == "err.conflict"

    new_current_term(client, as_role)

    assert enroll(client, headers, math.id).status_code == 201


def test_cancel_only_touches_the_current_term(client, fall_2026, student, course_id, as_role):
    _, headers = student
    cid = course_id("CS101")
    enroll(client, headers, cid)
    new_current_term(client, as_role)
    enroll(client, headers, cid)

    assert client.delete(f"/api/me/registrations/{cid}", headers=headers).status_code == 204

    assert client.get("/api/me/registrations", headers=headers).json()["count"] == 0
    history = client.get("/api/me/registrations/history", headers=headers).json()["terms"]
    assert [c["id"] for c in history[0]["courses"]] == [cid]


def test_history_needs_a_student_token(client, seeded, as_role):
    assert client.get("/api/me/registrations/history").status_code == 401
    assert client.get("/api/me/registrations/history", headers=as_role("teacher")).status_code == 403


# ------------------------------------------------------------- teacher and admin

def test_teacher_sees_only_students_of_the_current_term(client, fall_2026, student, course_id, as_role,
                                                        user_by_email, headers_for):
    user, headers = student
    enroll(client, headers, course_id("CS101"))
    teacher = headers_for(user_by_email(CS101_TEACHER))

    def students():
        body = client.get("/api/teacher/students", params={"courseId": course_id("CS101")},
                          headers=teacher).json()
        return [row["student"]["id"] for row in body["courses"][0]["students"]]

    assert students() == [user.id]
    new_current_term(client, as_role)
    assert students() == []


def test_teacher_cannot_grade_a_registration_of_a_past_term(client, fall_2026, student, course_id, as_role,
                                                            user_by_email, headers_for):
    user, headers = student
    enroll(client, headers, course_id("CS101"))
    new_current_term(client, as_role)

    response = client.post("/api/teacher/grades",
                           json={"courseId": course_id("CS101"), "userId": user.id, "letter": "A"},
                           headers=headers_for(user_by_email(CS101_TEACHER)))

    assert response.status_code == 409 and err(response) == "err.notRegistered"


def test_course_with_only_past_registrations_cannot_be_deleted(client, fall_2026, student, course_id, as_role):
    _, headers = student
    cid = course_id("CS101")
    enroll(client, headers, cid)
    new_current_term(client, as_role)

    response = client.delete(f"/api/admin/courses/{cid}", headers=as_role("admin"))

    assert response.status_code == 409 and err(response) == "err.courseHasRegistrations"
    assert response.json()["detail"]["params"] == {"count": 1}


# ------------------------------------------------------------- upgrading an old database

def test_stage2_database_is_upgraded(client, seeded, course_id):
    """A kbtu.db from stage 1/2 (registrations without term_id) keeps its data."""
    from sqlalchemy import inspect, select, text

    from app.database import _upgrade_registrations_to_terms, engine
    from app.models import AcademicTerm, Registration, User

    student_id = seeded.scalar(select(User.id).where(User.email == "student@kbtu.kz"))
    seeded.close()
    with engine.begin() as conn:
        conn.execute(text("DROP TABLE registrations"))
        conn.execute(text(
            "CREATE TABLE registrations (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, "
            "course_id INTEGER NOT NULL, created_at DATETIME NOT NULL, "
            "CONSTRAINT uq_registrations_user_course UNIQUE (user_id, course_id))"))
        conn.execute(text("CREATE INDEX ix_registrations_user_id ON registrations (user_id)"))
        conn.execute(text("INSERT INTO registrations VALUES (5, :u, :c, '2026-09-01 10:00:00.000000')"),
                     {"u": student_id, "c": course_id("CS101")})

    _upgrade_registrations_to_terms()
    _upgrade_registrations_to_terms()     # a second run changes nothing

    assert "term_id" in {c["name"] for c in inspect(engine).get_columns("registrations")}
    current = seeded.scalar(select(AcademicTerm).where(AcademicTerm.is_current.is_(True)))
    row = seeded.scalar(select(Registration))
    assert (row.id, row.user_id, row.course_id, row.term_id) == (5, student_id, course_id("CS101"), current.id)
    unique = inspect(engine).get_unique_constraints("registrations")
    assert {"user_id", "course_id", "term_id"} in [set(u["column_names"]) for u in unique]
