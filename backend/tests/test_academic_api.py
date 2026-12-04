"""Stage 2 API: academic profiles, terms, grades, GPA, RBAC, and that course
registration keeps working."""

from datetime import date

import pytest

PROFILE = {
    "faculty": {"en": "School of IT and Engineering", "ru": "Школа ИТиИ", "kk": "АТИМ"},
    "specialty": {"en": "Information Systems", "ru": "Информационные системы", "kk": "Ақпараттық жүйелер"},
    "department": {"en": "Department of IS", "ru": "Кафедра ИС", "kk": "АЖ кафедрасы"},
    "degree": "bachelor",
    "studyYear": 2,
    "programYears": 4,
    "enrollmentYear": 2025,
    "academicStatus": "active",
    "requiredCredits": 240,
}

# course -> its teacher account (app/seed_data.py)
CS101_TEACHER = "john.smith@kbtu.kz"
MATH101_TEACHER = "sarah.wilson@kbtu.kz"


# ------------------------------------------------------------- helpers

def err(response):
    return response.json()["detail"]["code"]


@pytest.fixture()
def current_term(seeded):
    from app.services.academics import ensure_current_term

    return ensure_current_term(seeded, date(2026, 11, 27))       # fall 2026


@pytest.fixture()
def course_id(seeded):
    from sqlalchemy import select

    from app.models import Course

    def _get(code):
        return seeded.scalar(select(Course.id).where(Course.code == code))

    return _get


@pytest.fixture()
def student(seeded, make_student, headers_for):
    """A fresh student and their headers."""
    user = make_student()
    return user, headers_for(user)


@pytest.fixture()
def teacher_headers(user_by_email, headers_for):
    def _headers(email):
        return headers_for(user_by_email(email))
    return _headers


def enroll(client, headers, cid):
    response = client.post("/api/me/registrations", json={"courseId": cid}, headers=headers)
    assert response.status_code == 201, response.text
    return response


def give(client, headers, cid, user_id, letter):
    return client.post("/api/teacher/grades", json={"courseId": cid, "userId": user_id, "letter": letter},
                       headers=headers)


# ------------------------------------------------------------- academic profile

def test_admin_creates_updates_and_reads_a_profile(client, as_role, student):
    user, headers = student
    created = client.put(f"/api/admin/users/{user.id}/academic-profile", json=PROFILE, headers=as_role("admin"))
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["userId"] == user.id and body["studentId"] == user.student_id
    assert body["faculty"]["ru"] == "Школа ИТиИ" and body["department"]["kk"] == "АЖ кафедрасы"
    assert (body["studyYear"], body["programYears"], body["enrollmentYear"]) == (2, 4, 2025)
    assert body["academicStatus"] == "active" and body["isDemo"] is False

    updated = client.put(f"/api/admin/users/{user.id}/academic-profile",
                         json=PROFILE | {"studyYear": 3, "department": None}, headers=as_role("admin"))
    assert updated.status_code == 200 and updated.json()["studyYear"] == 3
    assert updated.json()["department"] is None

    mine = client.get("/api/me/academic-profile", headers=headers)
    assert mine.status_code == 200 and mine.json()["studyYear"] == 3
    listed = client.get("/api/admin/academic-profiles", headers=as_role("admin")).json()
    assert [p["userId"] for p in listed] == [user.id]


def test_profile_validation(client, as_role, student, user_by_email):
    user, _ = student
    url = f"/api/admin/users/{user.id}/academic-profile"
    admin = as_role("admin")

    bad_year = client.put(url, json=PROFILE | {"studyYear": 5, "programYears": 4}, headers=admin)
    assert bad_year.status_code == 422 and err(bad_year) == "err.validation"
    extra = client.put(url, json=PROFILE | {"gpa": 4.0}, headers=admin)            # GPA is never sent
    assert extra.status_code == 422
    bad_status = client.put(url, json=PROFILE | {"academicStatus": "expelled"}, headers=admin)
    assert bad_status.status_code == 422

    teacher = user_by_email("teacher@kbtu.kz")
    not_student = client.put(f"/api/admin/users/{teacher.id}/academic-profile", json=PROFILE, headers=admin)
    assert not_student.status_code == 409 and err(not_student) == "err.notStudent"
    missing = client.put("/api/admin/users/99999/academic-profile", json=PROFILE, headers=admin)
    assert missing.status_code == 404 and err(missing) == "err.studentNotFound"


def test_profile_not_set_up_yet_is_a_404_not_invented_data(client, student):
    _, headers = student
    response = client.get("/api/me/academic-profile", headers=headers)
    assert response.status_code == 404 and err(response) == "err.profileNotFound"


def test_admin_deletes_a_profile(client, as_role, student):
    user, headers = student
    url = f"/api/admin/users/{user.id}/academic-profile"
    client.put(url, json=PROFILE, headers=as_role("admin"))
    assert client.delete(url, headers=as_role("admin")).status_code == 204
    assert client.get("/api/me/academic-profile", headers=headers).status_code == 404
    assert client.delete(url, headers=as_role("admin")).status_code == 404


# ------------------------------------------------------------- RBAC

@pytest.mark.parametrize("path", ["/api/me/academic-profile", "/api/me/grades", "/api/me/academic-summary"])
def test_student_endpoints_need_a_student_token(client, as_role, path):
    assert client.get(path).status_code == 401
    assert err(client.get(path, headers=as_role("teacher"))) == "auth.denied"
    assert client.get(path, headers=as_role("admin")).status_code == 403


@pytest.mark.parametrize("method, path, body", [
    ("get", "/api/teacher/students", None),
    ("post", "/api/teacher/grades", {"courseId": 1, "userId": 1, "letter": "A"}),
    ("put", "/api/teacher/grades/1", {"letter": "A"}),
])
def test_teacher_endpoints_need_a_teacher_token(client, as_role, method, path, body):
    call = getattr(client, method)
    kwargs = {"json": body} if body else {}
    assert call(path, **kwargs).status_code == 401
    for role in ("student", "admin"):
        response = call(path, headers=as_role(role), **kwargs)
        assert response.status_code == 403 and err(response) == "auth.denied", role


@pytest.mark.parametrize("method, path", [
    ("get", "/api/admin/academic-profiles"),
    ("get", "/api/admin/users/1/academic-profile"),
    ("put", "/api/admin/users/1/academic-profile"),
    ("delete", "/api/admin/users/1/academic-profile"),
    ("get", "/api/admin/terms"),
    ("post", "/api/admin/terms"),
    ("put", "/api/admin/terms/1/current"),
])
def test_admin_academic_endpoints_need_an_admin_token(client, as_role, method, path):
    call = getattr(client, method)
    kwargs = {"json": PROFILE} if method == "put" and "profile" in path else {}
    if path == "/api/admin/terms" and method == "post":
        kwargs = {"json": {"year": 2027, "season": "spring"}}
    assert call(path, **kwargs).status_code == 401
    for role in ("student", "teacher"):
        assert call(path, headers=as_role(role), **kwargs).status_code == 403, role


# ------------------------------------------------------------- terms

def test_terms_one_current_at_a_time(client, as_role):
    admin = as_role("admin")
    fall = client.post("/api/admin/terms", json={"year": 2026, "season": "fall", "isCurrent": True}, headers=admin)
    assert fall.status_code == 201 and fall.json()["isCurrent"] is True
    spring = client.post("/api/admin/terms", json={"year": 2027, "season": "spring"}, headers=admin).json()
    assert spring["isCurrent"] is False

    duplicate = client.post("/api/admin/terms", json={"year": 2026, "season": "fall"}, headers=admin)
    assert duplicate.status_code == 409 and err(duplicate) == "err.termExists"

    switched = client.put(f"/api/admin/terms/{spring['id']}/current", headers=admin)
    assert switched.status_code == 200 and switched.json()["isCurrent"] is True
    terms = client.get("/api/admin/terms", headers=admin).json()
    assert [(t["season"], t["year"], t["isCurrent"]) for t in terms] == [("fall", 2026, False),
                                                                          ("spring", 2027, True)]
    assert client.put("/api/admin/terms/999/current", headers=admin).status_code == 404


def test_ensure_current_term_uses_the_calendar(seeded):
    from app.services.academics import current_term, ensure_current_term

    assert current_term(seeded) is None
    term = ensure_current_term(seeded, date(2027, 3, 1))
    assert (term.year, term.season, term.is_current) == (2027, "spring", True)
    # an existing current term is kept, whatever the date
    assert ensure_current_term(seeded, date(2027, 10, 1)).id == term.id


# ------------------------------------------------------------- grades and GPA

def test_new_student_has_no_gpa_and_no_grades(client, current_term, student):
    _, headers = student
    grades = client.get("/api/me/grades", headers=headers).json()
    summary = client.get("/api/me/academic-summary", headers=headers).json()
    assert grades == {"grades": [], "count": 0}
    assert summary["gpa"] is None and summary["earnedCredits"] == 0 and summary["terms"] == []
    assert summary["currentTerm"]["season"] == "fall" and summary["hasDemoData"] is False
    assert summary["requiredCredits"] is None and summary["progressPercent"] is None


def test_teacher_grades_their_student_and_the_student_sees_it(
        client, current_term, student, course_id, teacher_headers, as_role):
    user, headers = student
    as_admin = as_role("admin")
    client.put(f"/api/admin/users/{user.id}/academic-profile", json=PROFILE, headers=as_admin)
    enroll(client, headers, course_id("CS101"))          # 5 credits
    enroll(client, headers, course_id("MATH101"))        # 4 credits

    # before grading: both courses are "in progress"
    summary = client.get("/api/me/academic-summary", headers=headers).json()
    assert (summary["inProgressCourses"], summary["inProgressCredits"]) == (2, 9)

    john = teacher_headers(CS101_TEACHER)
    created = give(client, john, course_id("CS101"), user.id, "A-")
    assert created.status_code == 201, created.text
    grade = created.json()
    assert grade["letter"] == "A-" and grade["points"] == 3.67 and grade["passed"] is True
    assert grade["course"]["code"] == "CS101" and grade["course"]["id"] == course_id("CS101")
    assert grade["teacher"]["name"] == "John Smith" and grade["student"]["id"] == user.id
    assert grade["term"]["isCurrent"] is True and grade["source"] == "teacher" and grade["isDemo"] is False

    sarah = teacher_headers(MATH101_TEACHER)
    assert give(client, sarah, course_id("MATH101"), user.id, "B").status_code == 201

    mine = client.get("/api/me/grades", headers=headers).json()
    assert mine["count"] == 2 and [g["course"]["code"] for g in mine["grades"]] == ["CS101", "MATH101"]
    summary = client.get("/api/me/academic-summary", headers=headers).json()
    # (3.67*5 + 3.00*4) / 9 = 3.372 -> 3.37
    assert summary["gpa"] == 3.37 and summary["currentTermGpa"] == 3.37
    assert (summary["gradedCredits"], summary["earnedCredits"]) == (9, 9)
    assert summary["requiredCredits"] == 240 and summary["progressPercent"] == 3.8
    assert (summary["completedCourses"], summary["failedCourses"]) == (2, 0)
    assert (summary["inProgressCourses"], summary["inProgressCredits"]) == (0, 0)
    assert len(summary["terms"]) == 1 and summary["terms"][0]["gpa"] == 3.37

    # the teacher sees the grade next to the student
    listing = client.get("/api/teacher/students", headers=john).json()
    assert listing["term"]["season"] == "fall"
    cs101 = next(c for c in listing["courses"] if c["course"]["code"] == "CS101")
    row = next(r for r in cs101["students"] if r["student"]["id"] == user.id)
    assert row["grade"]["letter"] == "A-"


def test_teacher_changes_a_grade(client, current_term, student, course_id, teacher_headers):
    user, headers = student
    enroll(client, headers, course_id("CS101"))
    john = teacher_headers(CS101_TEACHER)
    grade_id = give(client, john, course_id("CS101"), user.id, "C").json()["id"]

    changed = client.put(f"/api/teacher/grades/{grade_id}", json={"letter": "B+"}, headers=john)
    assert changed.status_code == 200 and changed.json()["letter"] == "B+"
    assert client.get("/api/me/academic-summary", headers=headers).json()["gpa"] == 3.33

    bad = client.put(f"/api/teacher/grades/{grade_id}", json={"letter": "A+"}, headers=john)
    assert bad.status_code == 422
    assert client.put("/api/teacher/grades/99999", json={"letter": "A"}, headers=john).status_code == 404


def test_failed_course_counts_in_gpa_but_not_in_earned_credits(
        client, current_term, student, course_id, teacher_headers):
    user, headers = student
    enroll(client, headers, course_id("CS101"))
    enroll(client, headers, course_id("MATH101"))
    give(client, teacher_headers(CS101_TEACHER), course_id("CS101"), user.id, "A")
    give(client, teacher_headers(MATH101_TEACHER), course_id("MATH101"), user.id, "F")

    summary = client.get("/api/me/academic-summary", headers=headers).json()
    assert summary["gpa"] == round(4.0 * 5 / 9, 2)       # 2.22
    assert (summary["gradedCredits"], summary["earnedCredits"]) == (9, 5)
    assert (summary["completedCourses"], summary["failedCourses"]) == (1, 1)
    f = next(g for g in client.get("/api/me/grades", headers=headers).json()["grades"] if g["letter"] == "F")
    assert f["passed"] is False and f["points"] == 0.0


# ------------------------------------------------------------- ownership and other students' data

def test_teacher_cannot_grade_a_course_of_another_teacher(client, current_term, student, course_id, teacher_headers):
    user, headers = student
    enroll(client, headers, course_id("MATH101"))
    response = give(client, teacher_headers(CS101_TEACHER), course_id("MATH101"), user.id, "A")
    assert response.status_code == 403 and err(response) == "err.notYourCourse"

    listing = client.get(f"/api/teacher/students?courseId={course_id('MATH101')}",
                         headers=teacher_headers(CS101_TEACHER))
    assert listing.status_code == 403 and err(listing) == "err.notYourCourse"


def test_teacher_cannot_change_a_grade_of_another_teacher(client, current_term, student, course_id, teacher_headers):
    user, headers = student
    enroll(client, headers, course_id("MATH101"))
    grade_id = give(client, teacher_headers(MATH101_TEACHER), course_id("MATH101"), user.id, "B").json()["id"]

    response = client.put(f"/api/teacher/grades/{grade_id}", json={"letter": "A"},
                          headers=teacher_headers(CS101_TEACHER))
    assert response.status_code == 403 and err(response) == "err.notYourCourse"
    assert client.get("/api/me/grades", headers=headers).json()["grades"][0]["letter"] == "B"


def test_teacher_grades_only_registered_students(client, current_term, student, course_id, teacher_headers, user_by_email):
    user, _ = student                                      # not registered in CS101
    john = teacher_headers(CS101_TEACHER)
    not_registered = give(client, john, course_id("CS101"), user.id, "A")
    assert not_registered.status_code == 409 and err(not_registered) == "err.notRegistered"

    teacher = user_by_email("teacher@kbtu.kz")
    assert err(give(client, john, course_id("CS101"), teacher.id, "A")) == "err.studentNotFound"
    assert err(give(client, john, course_id("CS101"), 99999, "A")) == "err.studentNotFound"
    assert err(give(client, john, 99999, user.id, "A")) == "err.notFound"


def test_one_grade_per_course_and_term(client, current_term, student, course_id, teacher_headers):
    user, headers = student
    enroll(client, headers, course_id("CS101"))
    john = teacher_headers(CS101_TEACHER)
    first = give(client, john, course_id("CS101"), user.id, "A")
    again = give(client, john, course_id("CS101"), user.id, "B")
    assert again.status_code == 409 and err(again) == "err.gradeExists"
    assert again.json()["detail"]["params"]["id"] == first.json()["id"]


def test_grading_needs_a_current_term(client, seeded, student, course_id, teacher_headers):
    user, headers = student
    enroll(client, headers, course_id("CS101"))   # stage 3: enrolling makes today's term current
    # no current term any more (e.g. between semesters)
    from sqlalchemy import update
    from app.models import AcademicTerm
    seeded.execute(update(AcademicTerm).values(is_current=False))
    seeded.commit()
    response = give(client, teacher_headers(CS101_TEACHER), course_id("CS101"), user.id, "A")
    assert response.status_code == 409 and err(response) == "err.noCurrentTerm"
    assert client.get("/api/teacher/students", headers=teacher_headers(CS101_TEACHER)).json()["term"] is None


def test_past_term_grades_are_closed(client, current_term, student, course_id, teacher_headers, as_role):
    user, headers = student
    enroll(client, headers, course_id("CS101"))
    john = teacher_headers(CS101_TEACHER)
    grade_id = give(client, john, course_id("CS101"), user.id, "B").json()["id"]

    nxt = client.post("/api/admin/terms", json={"year": 2027, "season": "spring", "isCurrent": True},
                      headers=as_role("admin"))
    assert nxt.status_code == 201
    closed = client.put(f"/api/teacher/grades/{grade_id}", json={"letter": "A"}, headers=john)
    assert closed.status_code == 409 and err(closed) == "err.termClosed"


def test_students_never_see_each_others_grades(client, current_term, seeded, make_student, headers_for,
                                               course_id, teacher_headers):
    alice, bob = make_student(), make_student()
    a_headers, b_headers = headers_for(alice), headers_for(bob)
    enroll(client, a_headers, course_id("CS101"))
    enroll(client, b_headers, course_id("CS101"))
    john = teacher_headers(CS101_TEACHER)
    give(client, john, course_id("CS101"), alice.id, "A")
    give(client, john, course_id("CS101"), bob.id, "D")

    a = client.get("/api/me/grades", headers=a_headers).json()["grades"]
    b = client.get("/api/me/grades", headers=b_headers).json()["grades"]
    assert [g["letter"] for g in a] == ["A"] and [g["letter"] for g in b] == ["D"]
    # there is no way to ask for someone else: query parameters are ignored, ids are not accepted
    sneaky = client.get(f"/api/me/grades?userId={bob.id}&student_id={bob.id}", headers=a_headers).json()
    assert [g["letter"] for g in sneaky["grades"]] == ["A"]
    assert client.get(f"/api/me/academic-summary?userId={bob.id}", headers=a_headers).json()["gpa"] == 4.0
    # students cannot use the teacher or admin views either
    assert client.get("/api/teacher/students", headers=a_headers).status_code == 403
    assert client.get(f"/api/admin/users/{bob.id}/academic-profile", headers=a_headers).status_code == 403


def test_teacher_sees_only_students_of_own_courses(client, current_term, seeded, make_student, headers_for,
                                                   course_id, teacher_headers):
    in_cs, in_math = make_student(), make_student()
    enroll(client, headers_for(in_cs), course_id("CS101"))
    enroll(client, headers_for(in_math), course_id("MATH101"))

    listing = client.get("/api/teacher/students", headers=teacher_headers(CS101_TEACHER)).json()
    ids = {r["student"]["id"] for c in listing["courses"] for r in c["students"]}
    codes = {c["course"]["code"] for c in listing["courses"]}
    assert in_cs.id in ids and in_math.id not in ids
    assert "MATH101" not in codes and "CS101" in codes
    # the demo teacher account has no courses
    assert client.get("/api/teacher/students", headers=teacher_headers("teacher@kbtu.kz")).json()["courses"] == []


# ------------------------------------------------------------- demo data

def test_demo_seed_is_marked_and_matches_the_expected_gpa(client, seeded, user_by_email, headers_for):
    from app.seed_demo_academic import seed_demo_academic

    result = seed_demo_academic(seeded, date(2026, 11, 27))
    assert len(result["students"]) == 5 and len(result["profiles"]) == 6 and result["grades"] == ["100"]
    # idempotent: nothing is duplicated
    again = seed_demo_academic(seeded, date(2026, 11, 27))
    assert again["students"] == [] and again["profiles"] == [] and again["grades"] == ["0"]

    expected = {   # independent values: see tests/test_grading.py (frontend-e2e.js formula)
        "student@kbtu.kz": (3.54, 72), "a.sadvakassova@kbtu.kz": (3.9, 112),
        "m.zhaksybekova@kbtu.kz": (2.66, 68), "a.kim@kbtu.kz": (3.2, 72),
        "d.omarov@kbtu.kz": (3.73, 36), "a.tleuov@kbtu.kz": (None, 0),
    }
    for email, (gpa, earned) in expected.items():
        headers = headers_for(user_by_email(email))
        summary = client.get("/api/me/academic-summary", headers=headers).json()
        assert (summary["gpa"], summary["earnedCredits"]) == (gpa, earned), email
        profile = client.get("/api/me/academic-profile", headers=headers).json()
        assert profile["isDemo"] is True and profile["specialty"]["en"] in ("Information Systems",
                                                                           "Software Engineering")
        grades = client.get("/api/me/grades", headers=headers).json()["grades"]
        assert all(g["isDemo"] and g["source"] == "demo" and g["course"]["id"] is None for g in grades)
        assert summary["hasDemoData"] is True

    # demo history never shows up in the catalogue: still the 21 original courses
    courses = client.get("/api/courses", headers=headers_for(user_by_email("student@kbtu.kz"))).json()
    assert len(courses) == 21 and not any(c["code"] == "CSCI1101" for c in courses)


def test_demo_seed_keeps_a_real_profile_and_teachers_cannot_edit_demo_grades(
        client, seeded, as_role, user_by_email, headers_for, teacher_headers):
    from app.seed_demo_academic import seed_demo_academic

    student = user_by_email("student@kbtu.kz")
    client.put(f"/api/admin/users/{student.id}/academic-profile", json=PROFILE, headers=as_role("admin"))
    result = seed_demo_academic(seeded, date(2026, 11, 27))
    assert "student@kbtu.kz" in result["skipped"]
    profile = client.get("/api/me/academic-profile", headers=headers_for(student)).json()
    assert profile["isDemo"] is False and profile["enrollmentYear"] == 2025

    kim = user_by_email("a.kim@kbtu.kz")
    demo_grade = client.get("/api/me/grades", headers=headers_for(kim)).json()["grades"][0]
    response = client.put(f"/api/teacher/grades/{demo_grade['id']}", json={"letter": "F"},
                          headers=teacher_headers(CS101_TEACHER))
    assert response.status_code == 403 and err(response) == "err.notYourCourse"


# ------------------------------------------------------------- course registration keeps working

def test_registration_flow_is_unchanged(client, current_term, student, course_id):
    _, headers = student
    cs101 = course_id("CS101")
    assert client.post("/api/me/registrations/check", json={"courseId": cs101}, headers=headers).status_code == 200
    enroll(client, headers, cs101)
    mine = client.get("/api/me/registrations", headers=headers).json()
    # stage 3 added only "term" (the current term of these courses)
    assert set(mine) == {"courses", "count", "totalCredits", "term"} and mine["count"] == 1
    dup = client.post("/api/me/registrations", json={"courseId": cs101}, headers=headers)
    assert dup.status_code == 409 and err(dup) == "err.alreadyRegistered"
    # without a grade, cancelling works exactly as before
    assert client.delete(f"/api/me/registrations/{cs101}", headers=headers).status_code == 204
    assert client.get("/api/me/registrations", headers=headers).json()["count"] == 0


def test_a_graded_course_cannot_be_dropped(client, current_term, student, course_id, teacher_headers):
    user, headers = student
    enroll(client, headers, course_id("CS101"))
    give(client, teacher_headers(CS101_TEACHER), course_id("CS101"), user.id, "B")

    response = client.delete(f"/api/me/registrations/{course_id('CS101')}", headers=headers)
    assert response.status_code == 409 and err(response) == "err.gradedCourse"
    assert response.json()["detail"]["params"] == {"code": "CS101"}
    assert client.get("/api/me/registrations", headers=headers).json()["count"] == 1
