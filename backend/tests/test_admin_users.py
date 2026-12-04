"""Stage 3: admin edits / deletes accounts and sees all registrations."""

from datetime import date

import pytest


def err(response):
    return response.json()["detail"]["code"]


def account(user, **changes):
    body = {"name": user.name, "email": user.email, "role": user.role.value, "studentId": user.student_id}
    body.update(changes)
    return body


@pytest.fixture()
def fall_2026(seeded):
    from app.services.academics import ensure_current_term

    return ensure_current_term(seeded, date(2026, 11, 27))


@pytest.fixture()
def course_id(seeded):
    from sqlalchemy import select

    from app.models import Course

    return lambda code: seeded.scalar(select(Course.id).where(Course.code == code))


def enroll(client, headers, cid):
    response = client.post("/api/me/registrations", json={"courseId": cid}, headers=headers)
    assert response.status_code == 201, response.text


# ------------------------------------------------------------- read / update

def test_admin_reads_one_user(client, as_role, user_by_email):
    student = user_by_email("student@kbtu.kz")

    response = client.get(f"/api/admin/users/{student.id}", headers=as_role("admin"))

    assert response.status_code == 200
    assert response.json() == {"id": student.id, "name": student.name, "studentId": student.student_id,
                               "email": "student@kbtu.kz", "role": "student"}
    assert err(client.get("/api/admin/users/999999", headers=as_role("admin"))) == "err.userNotFound"


def test_admin_updates_name_email_and_student_id(client, seeded, as_role, make_user):
    user = make_user("student")

    response = client.put(f"/api/admin/users/{user.id}", headers=as_role("admin"),
                          json=account(user, name="Renamed Student", email="  NEW.Mail@KBTU.kz ",
                                       studentId="26B000001"))

    assert response.status_code == 200
    assert response.json() == {"id": user.id, "name": "Renamed Student", "studentId": "26B000001",
                               "email": "new.mail@kbtu.kz", "role": "student"}


def test_admin_can_reset_a_password(client, seeded, as_role, make_user):
    user = make_user("teacher", email="reset.me@kbtu.kz")

    response = client.put(f"/api/admin/users/{user.id}", headers=as_role("admin"),
                          json=account(user, password="BrandNew123"))

    assert response.status_code == 200

    def login(password):
        return client.post("/api/auth/login", json={"email": "reset.me@kbtu.kz", "password": password})

    assert login("password123").status_code == 401
    assert login("BrandNew123").status_code == 200


def test_update_keeps_email_and_student_id_unique(client, seeded, as_role, make_user):
    first, second = make_user("student"), make_user("student")
    admin = as_role("admin")

    taken_email = client.put(f"/api/admin/users/{second.id}", headers=admin, json=account(second, email=first.email))
    taken_id = client.put(f"/api/admin/users/{second.id}", headers=admin,
                          json=account(second, studentId=first.student_id))

    assert taken_email.status_code == 409 and err(taken_email) == "auth.emailTaken"
    assert taken_id.status_code == 409 and err(taken_id) == "auth.idTaken"


def test_update_validation(client, seeded, as_role, make_user):
    user = make_user("student")
    admin = as_role("admin")
    for bad in (account(user, studentId=None), account(user, email="not-an-email"),
                account(user, role="root"), account(user, password="123"), {**account(user), "extra": 1}):
        assert client.put(f"/api/admin/users/{user.id}", headers=admin, json=bad).status_code == 422, bad


def test_role_change_of_a_free_account(client, seeded, as_role, make_user):
    user = make_user("student")

    response = client.put(f"/api/admin/users/{user.id}", headers=as_role("admin"),
                          json=account(user, role="teacher", studentId=None))

    assert response.status_code == 200 and response.json()["role"] == "teacher"


def test_admin_cannot_remove_their_own_admin_role(client, as_role, user_by_email):
    admin_user = user_by_email("admin@kbtu.kz")

    response = client.put(f"/api/admin/users/{admin_user.id}", headers=as_role("admin"),
                          json=account(admin_user, role="teacher"))

    assert response.status_code == 409 and err(response) == "err.selfRoleChange"


def test_teacher_with_courses_keeps_the_role(client, as_role, user_by_email):
    teacher = user_by_email("john.smith@kbtu.kz")
    admin = as_role("admin")

    changed = client.put(f"/api/admin/users/{teacher.id}", headers=admin,
                         json=account(teacher, role="student", studentId="26B000002"))
    deleted = client.delete(f"/api/admin/users/{teacher.id}", headers=admin)

    for response in (changed, deleted):
        assert response.status_code == 409 and err(response) == "err.teacherHasCourses"
        assert response.json()["detail"]["params"]["count"] >= 1


def test_student_with_registrations_keeps_the_role(client, fall_2026, as_role, make_student, headers_for,
                                                   course_id):
    user = make_student()
    enroll(client, headers_for(user), course_id("CS101"))

    response = client.put(f"/api/admin/users/{user.id}", headers=as_role("admin"),
                          json=account(user, role="teacher", studentId=None))

    assert response.status_code == 409 and err(response) == "err.userHasRegistrations"


# ------------------------------------------------------------- delete

def test_admin_deletes_a_student_and_frees_the_seat(client, fall_2026, as_role, make_student, headers_for,
                                                   course_id):
    user = make_student()
    cid = course_id("CS101")
    admin = as_role("admin")
    before = client.get(f"/api/courses/{cid}", headers=admin).json()["seatsLeft"]
    enroll(client, headers_for(user), cid)

    assert client.delete(f"/api/admin/users/{user.id}", headers=admin).status_code == 204

    assert client.get(f"/api/courses/{cid}", headers=admin).json()["seatsLeft"] == before
    assert err(client.get(f"/api/admin/users/{user.id}", headers=admin)) == "err.userNotFound"
    # the deleted account's token no longer works
    assert client.get("/api/auth/me", headers=headers_for(user)).status_code == 401


def test_admin_cannot_delete_themselves(client, as_role, user_by_email):
    admin_user = user_by_email("admin@kbtu.kz")

    response = client.delete(f"/api/admin/users/{admin_user.id}", headers=as_role("admin"))

    assert response.status_code == 409 and err(response) == "err.cannotDeleteSelf"


def test_student_with_grades_cannot_be_deleted(client, fall_2026, as_role, make_student, headers_for,
                                               user_by_email, course_id):
    user = make_student()
    enroll(client, headers_for(user), course_id("CS101"))
    teacher = user_by_email("john.smith@kbtu.kz")
    graded = client.post("/api/teacher/grades", headers=headers_for(teacher),
                         json={"courseId": course_id("CS101"), "userId": user.id, "letter": "A"})
    assert graded.status_code == 201

    response = client.delete(f"/api/admin/users/{user.id}", headers=as_role("admin"))

    assert response.status_code == 409 and err(response) == "err.userHasGrades"


def test_unknown_user_cannot_be_deleted(client, as_role):
    assert err(client.delete("/api/admin/users/999999", headers=as_role("admin"))) == "err.userNotFound"


# ------------------------------------------------------------- registrations overview

def test_admin_sees_registrations_of_the_current_term(client, fall_2026, as_role, make_student, headers_for,
                                                      course_id):
    admin = as_role("admin")
    first, second = make_student(), make_student()
    enroll(client, headers_for(first), course_id("CS101"))
    enroll(client, headers_for(second), course_id("CS101"))
    enroll(client, headers_for(second), course_id("MATH101"))

    rows = client.get("/api/admin/registrations", headers=admin).json()
    assert [(r["course"]["code"], r["student"]["id"]) for r in rows] == [
        ("CS101", first.id), ("CS101", second.id), ("MATH101", second.id)]
    assert rows[0]["term"]["id"] == fall_2026.id and rows[0]["student"]["studentId"] == first.student_id

    by_course = client.get("/api/admin/registrations", params={"courseId": course_id("MATH101")}, headers=admin)
    by_user = client.get("/api/admin/registrations", params={"userId": first.id}, headers=admin)
    assert [r["student"]["id"] for r in by_course.json()] == [second.id]
    assert [r["course"]["code"] for r in by_user.json()] == ["CS101"]


def test_registrations_of_a_past_term(client, fall_2026, as_role, make_student, headers_for, course_id):
    admin = as_role("admin")
    user = make_student()
    enroll(client, headers_for(user), course_id("CS101"))
    client.post("/api/admin/terms", json={"year": 2027, "season": "spring", "isCurrent": True}, headers=admin)

    assert client.get("/api/admin/registrations", headers=admin).json() == []
    old = client.get("/api/admin/registrations", params={"termId": fall_2026.id}, headers=admin).json()
    assert [r["student"]["id"] for r in old] == [user.id]
    missing = client.get("/api/admin/registrations", params={"termId": 999}, headers=admin)
    assert missing.status_code == 404 and err(missing) == "err.termNotFound"


def test_no_current_term_means_no_registrations(client, seeded, as_role):
    assert client.get("/api/admin/registrations", headers=as_role("admin")).json() == []


@pytest.mark.parametrize("method, path", [
    ("get", "/api/admin/users/1"),
    ("put", "/api/admin/users/1"),
    ("delete", "/api/admin/users/1"),
    ("get", "/api/admin/registrations"),
])
def test_new_admin_endpoints_need_the_admin_role(client, as_role, method, path):
    for role in ("student", "teacher"):
        kwargs = {"json": {}} if method == "put" else {}
        response = getattr(client, method)(path, headers=as_role(role), **kwargs)
        assert response.status_code == 403, (role, method, path)
    assert getattr(client, method)(path).status_code == 401
