# Aim and objectives

## Problem and users

KBTU students choose and register for courses every semester. Today they have to
compare the course list, the timetable and the free seats by hand, so they often
pick two courses at the same time or a course that is already full, and find out
only later. Teachers need a simple place to see who is in their course and to give
grades; the registrar's office (admins) needs one place where the official timetable,
the terms and the accounts are kept correct.

**Users:** students (main users), teachers, administrators (registrar's office).

## Aim

Build a web system where KBTU students register for any of the 21 catalogue courses online
in KZ, RU or EN, with 0 timetable conflicts and 0 overbooked courses, checked by the server
before a registration is saved.

**How we measure it:** 21 courses in the catalogue (`tests/test_seed_courses.py`); every page and every
course name in 3 languages (`frontend/js/i18n.js`, `tests/test_seed_data.py`); 0 conflicts and 0 overbooking
even when many students enroll at the same moment (`tests/test_enrollment_concurrency.py`).

## Objectives

Each objective can be checked in the running API (`/api/docs`) or in the tests.

| # | Objective | How we check it |
|---|---|---|
| 1 | Secure accounts: passwords only as PBKDF2 hashes, JWT login, lock for 5 minutes after 3 wrong passwords, logout revokes the token. | 3 wrong passwords on `POST /api/auth/login` -> `429 auth.locked`; `tests/test_lockout_api.py`, `test_security.py`, `test_auth_api.py` |
| 2 | Search and filter the 21 courses by name (EN/RU/KK), code, instructor, category, day, credits and free seats. | `GET /api/courses?term=математика&onlyAvailable=true`; `tests/test_catalog.py`, `test_courses_api.py` |
| 3 | Refuse an enrollment if the course is full or overlaps in time with the student's courses of the current term; never give the last seat twice. | two clashing courses -> `409 err.conflict`; `tests/test_enrollment_rules.py`, `test_enrollment_sql.py`, `test_enrollment_concurrency.py` |
| 4 | Keep registrations per term: a new term starts empty, old registrations become history. | admin makes a new term current -> `GET /api/me/registrations/history`; `tests/test_registration_terms.py` |
| 5 | All user-visible data in Kazakh, Russian and English; errors as translation codes. | every course / profile has `{en, ru, kk}`; `tests/test_seed_data.py`, `docs/API.md` section 4 |
| 6 | Teachers grade only students of their own courses in the current term; GPA is computed on the server. | `POST /api/teacher/grades` on another teacher's course -> `403 err.notYourCourse`; `tests/test_academic_api.py`, `test_grading.py` |
| 7 | Only admins manage courses, users, terms and profiles; data with history is protected from deletion. | student token on `/api/admin/...` -> `403`; `tests/test_rbac.py`, `test_admin_users.py`, `test_staff_profiles.py` |
