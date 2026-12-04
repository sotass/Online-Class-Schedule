"""Stage 3: staff profile of a teacher (faculty, department, position, office)."""

from datetime import date

TEACHER = "john.smith@kbtu.kz"

PROFILE = {
    "faculty": {"en": "School of IT and Engineering", "ru": "Школа ИТиИ", "kk": "АТИМ"},
    "department": {"en": "Department of Computer Science", "ru": "Кафедра компьютерных наук",
                   "kk": "Информатика кафедрасы"},
    "position": {"en": "Associate Professor", "ru": "Ассоциированный профессор", "kk": "Қауымдастырылған профессор"},
    "office": "room 412",
}


def err(response):
    return response.json()["detail"]["code"]


def url(user_id):
    return f"/api/admin/users/{user_id}/staff-profile"


def test_admin_creates_reads_and_replaces_a_staff_profile(client, as_role, user_by_email):
    teacher = user_by_email(TEACHER)
    admin = as_role("admin")

    created = client.put(url(teacher.id), json=PROFILE, headers=admin)
    assert created.status_code == 201
    body = created.json()
    assert body["userId"] == teacher.id and body["name"] == "John Smith" and body["email"] == TEACHER
    assert body["department"] == PROFILE["department"] and body["position"] == PROFILE["position"]
    assert body["office"] == "room 412" and body["isDemo"] is False

    changed = client.put(url(teacher.id), json={**PROFILE, "faculty": None, "office": None}, headers=admin)
    assert changed.status_code == 200
    assert changed.json()["faculty"] is None and changed.json()["office"] is None

    assert client.get(url(teacher.id), headers=admin).json() == changed.json()


def test_teacher_reads_only_their_own_profile(client, as_role, user_by_email, headers_for):
    teacher = user_by_email(TEACHER)
    mine = headers_for(teacher)
    assert err(client.get("/api/teacher/profile", headers=mine)) == "err.profileNotFound"

    client.put(url(teacher.id), json=PROFILE, headers=as_role("admin"))

    response = client.get("/api/teacher/profile", headers=mine)
    assert response.status_code == 200 and response.json()["userId"] == teacher.id
    other = headers_for(user_by_email("sarah.wilson@kbtu.kz"))
    assert client.get("/api/teacher/profile", headers=other).status_code == 404


def test_only_teachers_have_a_staff_profile(client, as_role, user_by_email):
    admin = as_role("admin")
    student = user_by_email("student@kbtu.kz")

    response = client.put(url(student.id), json=PROFILE, headers=admin)
    assert response.status_code == 409 and err(response) == "err.notTeacher"
    assert err(client.put(url(999999), json=PROFILE, headers=admin)) == "err.userNotFound"


def test_staff_profile_validation(client, as_role, user_by_email):
    teacher = user_by_email(TEACHER)
    admin = as_role("admin")
    for bad in ({**PROFILE, "department": None}, {**PROFILE, "position": {"en": "x", "ru": "y"}},
                {**PROFILE, "office": ""}, {**PROFILE, "office": "x" * 51}, {**PROFILE, "rank": "boss"}):
        assert client.put(url(teacher.id), json=bad, headers=admin).status_code == 422, bad


def test_admin_lists_and_deletes_staff_profiles(client, as_role, user_by_email):
    admin = as_role("admin")
    john, sarah = user_by_email(TEACHER), user_by_email("sarah.wilson@kbtu.kz")
    client.put(url(sarah.id), json=PROFILE, headers=admin)
    client.put(url(john.id), json=PROFILE, headers=admin)

    listed = client.get("/api/admin/staff-profiles", headers=admin).json()
    assert [p["name"] for p in listed] == ["John Smith", "Sarah Wilson"]

    assert client.delete(url(john.id), headers=admin).status_code == 204
    assert client.delete(url(john.id), headers=admin).status_code == 204     # idempotent
    assert err(client.get(url(john.id), headers=admin)) == "err.profileNotFound"


def test_staff_profile_endpoints_check_roles(client, as_role, user_by_email):
    teacher = user_by_email(TEACHER)
    for role in ("student", "teacher"):
        headers = as_role(role)
        assert client.get("/api/admin/staff-profiles", headers=headers).status_code == 403
        assert client.put(url(teacher.id), json=PROFILE, headers=headers).status_code == 403
    assert client.get("/api/teacher/profile", headers=as_role("student")).status_code == 403
    assert client.get("/api/teacher/profile").status_code == 401


def test_deleting_the_teacher_account_removes_the_profile(client, seeded, as_role, make_user):
    from app.models import StaffProfile

    teacher_id = make_user("teacher", email="new.teacher@kbtu.kz").id
    admin = as_role("admin")
    assert client.put(url(teacher_id), json=PROFILE, headers=admin).status_code == 201

    assert client.delete(f"/api/admin/users/{teacher_id}", headers=admin).status_code == 204
    seeded.expire_all()
    assert seeded.get(StaffProfile, teacher_id) is None


def test_demo_seed_creates_staff_profiles_once(client, seeded, as_role, user_by_email):
    from app.seed_demo_academic import seed_demo_academic

    first = seed_demo_academic(seeded, date(2026, 11, 27))
    assert len(first["staff_profiles"]) == 16          # every seeded teacher has a course
    assert seed_demo_academic(seeded, date(2026, 11, 27))["staff_profiles"] == []

    profile = client.get(url(user_by_email(TEACHER).id), headers=as_role("admin")).json()
    assert profile["isDemo"] is True
    assert profile["department"]["en"] == "Department of Computer Science"
