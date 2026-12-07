"""Global search GET /api/search: courses, teachers and (admins only) students."""

import pytest

from app.seed_demo_academic import seed_demo_staff_profiles


def search(client, headers, q, **params):
    response = client.get("/api/search", params={"q": q, **params}, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def course_codes(body):
    return [c["code"] for c in body["courses"]]


def teacher_names(body):
    return [t["name"] for t in body["teachers"]]


# ------------------------------------------------------------- access

def test_search_requires_login(client, seeded):
    response = client.get("/api/search", params={"q": "cs"})

    assert response.status_code == 401
    assert response.json()["detail"]["code"] == "auth.loginFirst"


@pytest.mark.parametrize("role", ["student", "teacher"])
def test_only_admins_get_students(client, as_role, role):
    body = search(client, as_role(role), "student")

    assert body["students"] is None


def test_admin_finds_students_by_name_email_and_id(client, as_role, make_student):
    student = make_student()
    admin = as_role("admin")

    by_email = search(client, admin, student.email.upper())
    by_id = search(client, admin, student.student_id.lower())

    assert student.id in [s["id"] for s in by_email["students"]]
    assert student.id in [s["id"] for s in by_id["students"]]
    hit = next(s for s in by_id["students"] if s["id"] == student.id)
    assert set(hit) == {"id", "name", "email", "studentId"}      # never the password hash


def test_teachers_and_admins_are_never_returned_as_students(client, as_role):
    body = search(client, as_role("admin"), "kbtu.kz")

    assert body["students"]
    assert all(s["email"] not in ("admin@kbtu.kz", "teacher@kbtu.kz", "john.smith@kbtu.kz")
               for s in body["students"])


# ------------------------------------------------------------- three kinds of data

def test_one_query_finds_a_course_and_its_teacher(client, as_role):
    body = search(client, as_role("student"), "john smith")

    assert "CS101" in course_codes(body)
    assert teacher_names(body) == ["John Smith"]
    assert "CS101" in body["teachers"][0]["courses"]


def test_course_found_by_russian_and_kazakh_name_any_case(client, as_role):
    headers = as_role("student")

    assert "CS101" in course_codes(search(client, headers, "ВВЕДЕНИЕ В ПРОГРАММ"))
    assert "CS101" in course_codes(search(client, headers, "бағдарламалауға"))


def test_teacher_found_by_course_code(client, as_role):
    body = search(client, as_role("student"), "cs101")

    assert "John Smith" in teacher_names(body)


def test_teacher_found_by_department_in_kazakh(client, seeded, as_role):
    seed_demo_staff_profiles(seeded)
    seeded.commit()

    body = search(client, as_role("student"), "экономика кафедрасы")

    assert body["teachers"]
    assert all(t["department"]["kk"] == "Экономика кафедрасы" for t in body["teachers"])
    assert "email" not in body["teachers"][0]


def test_teachers_without_a_profile_are_still_found_by_name(client, as_role):
    body = search(client, as_role("student"), "sarah")

    assert teacher_names(body) == ["Sarah Wilson"]
    assert body["teachers"][0]["department"] is None


# ------------------------------------------------------------- edge cases

@pytest.mark.parametrize("q", ["", "   "])
def test_empty_query_returns_nothing(client, as_role, q):
    body = search(client, as_role("admin"), q)

    assert body == {"query": "", "courses": [], "teachers": [], "students": []}


def test_spaces_inside_the_query_are_normalised(client, as_role):
    body = search(client, as_role("student"), "  john    smith ")

    assert body["query"] == "john smith"
    assert teacher_names(body) == ["John Smith"]


def test_no_match(client, as_role):
    body = search(client, as_role("admin"), "zzzz-no-such-thing")

    assert body["courses"] == [] and body["teachers"] == [] and body["students"] == []


def test_too_long_query_is_refused(client, as_role):
    response = client.get("/api/search", params={"q": "x" * 101}, headers=as_role("student"))

    assert response.status_code == 422


def test_demo_office_is_a_number_without_english_words(client, seeded, as_role):
    seed_demo_staff_profiles(seeded)
    seeded.commit()

    offices = [t["office"] for t in search(client, as_role("student"), "кафедра")["teachers"] if t["office"]]

    assert offices and all(o.isdigit() for o in offices)


def test_old_demo_office_text_is_fixed_on_the_next_seed(client, seeded, as_role):
    from app.models import StaffProfile

    seed_demo_staff_profiles(seeded)
    profile = seeded.query(StaffProfile).filter(StaffProfile.office.isnot(None)).first()
    profile.office = "room " + profile.office          # how stage 3 demo data looked
    seeded.commit()

    seed_demo_staff_profiles(seeded)

    seeded.refresh(profile)
    assert profile.office.isdigit()
