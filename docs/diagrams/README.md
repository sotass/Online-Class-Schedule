# Diagrams

| File | What it is |
|---|---|
| `use_case_diagram.png` / `.svg` | Use-case diagram: 4 actors, 19 use cases |
| `er_diagram.png` | ER diagram rendered from `er_diagram.mmd` |
| `er_diagram.mmd` | ER diagram source (Mermaid); GitHub shows it as a picture |

Both diagrams follow the real code: tables come from `backend/app/models.py`,
use cases come from the API routers in `backend/app/routers/`.

## Use-case diagram

![Use-case diagram](use_case_diagram.png)

| Actor | Who it is | Use cases (API) |
|---|---|---|
| Guest | not logged in | register (`POST /api/auth/register`), log in (`POST /api/auth/login`) |
| Student | `role = student` | search and filter courses, view details (`/api/courses`), enroll, cancel, my courses of the current term (`/api/me/registrations`), registration history (`/api/me/registrations/history`), grades and GPA (`/api/me/grades`, `/api/me/academic-summary`) |
| Teacher | `role = teacher` | my courses, my students, give / change a grade, my staff profile (`/api/teacher/...`) |
| Admin | `role = admin` | manage courses, users, terms, student and staff profiles; view all registrations (`/api/admin/...`) |

"Enroll in a course" always **includes** "Check time conflict and free seats":
the server refuses the enrollment if the student already has a course at the same time in the
current term or the course has no free seats (`backend/app/services/enrollment.py`, `decide()` and `ENROLL_SQL`).

## ER diagram

![ER diagram](er_diagram.png)

Source: [er_diagram.mmd](er_diagram.mmd). `*_en_ru_kk` in the picture means three columns
(`name_en`, `name_ru`, `name_kk`).

### Keys and rules

| Table | Primary key | Foreign keys | Other rules |
|---|---|---|---|
| `users` | `id` | none | `email` and `student_id` UNIQUE; `role` is student / teacher / admin |
| `courses` | `id` (AUTOINCREMENT, ids are never reused) | `teacher_id` -> `users.id` **RESTRICT** (a teacher with courses cannot be deleted) | `code` UNIQUE; CHECK: credits 1-10, seats 1-500, day mon-fri, `start_time < end_time`, names in all 3 languages |
| `academic_terms` | `id` | none | UNIQUE (`year`, `season`); partial unique index: only one row with `is_current = 1` |
| `registrations` | `id` | `user_id` -> `users.id` **CASCADE**; `course_id` -> `courses.id` **RESTRICT**; `term_id` -> `academic_terms.id` **RESTRICT** | UNIQUE (`user_id`, `course_id`, `term_id`): one registration per course per term |
| `student_profiles` | `user_id` (also FK -> `users.id` **CASCADE**, 1:1) | | CHECK: degree, status, `study_year <= program_years`, years 1990-2100 |
| `staff_profiles` | `user_id` (also FK -> `users.id` **CASCADE**, 1:1) | | department and position in 3 languages are required; CHECK on `office` length |
| `grades` | `id` | `student_id` -> `users.id` **CASCADE**; `course_id` -> `courses.id` **SET NULL**; `term_id` -> `academic_terms.id` **RESTRICT**; `teacher_id` -> `users.id` **SET NULL** | UNIQUE (`student_id`, `term_id`, `course_code`); letter A ... F; course code, name and credits are copied so a transcript never changes |
| `revoked_tokens` | `jti` | `user_id` -> `users.id` **CASCADE** | rows are deleted after the token expires |
| `login_attempts` | `email` | none (also counts emails without an account) | after 3 wrong passwords the email is locked for 5 minutes |

`registrations` is the link table of the many-to-many relation between students and courses,
and since stage 3 it also says in which term. `grades` links a student, a course, a term and a teacher.

### Why these ON DELETE rules

- **CASCADE** where the child has no meaning without the parent: a deleted account loses its
  registrations, profiles and revoked tokens.
- **RESTRICT** where deleting would destroy history: a course or a term with registrations,
  a teacher with courses.
- **SET NULL** for grades: if a course or a teacher account disappears, the grade stays in the
  transcript with its copied course code and name.
- The API checks the same rules first and returns a clear error (`err.courseHasRegistrations`,
  `err.teacherHasCourses`, `err.userHasGrades`), so the database rule is the last safety net.

### How the diagrams were made

- Use-case: SVG drawn by a small Python script, PNG made with Playwright (Chromium screenshot).
- ER: written in Mermaid by hand from `models.py`, PNG rendered with mermaid.js.
- Checked against the code: every table, column, PK, FK and ON DELETE rule above was compared
  with `backend/app/models.py`; the constraints are covered by `tests/test_course_constraints.py`,
  `tests/test_enrollment_sql.py` and `tests/test_registration_terms.py`.
