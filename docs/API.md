# API reference (for the new frontend)

The backend is a pure JSON REST API. Everything is under `/api`.
Interactive documentation with a "Try it out" button: <http://127.0.0.1:8000/api/docs>
(OpenAPI schema: `/api/openapi.json`).

- Base URL in development: `http://127.0.0.1:8000`
- All request and response bodies are JSON (`Content-Type: application/json`).
- Field names are camelCase (`studentId`, `seatsLeft`, `teacherId`).
- Times are `"HH:MM"` (24 h). Dates are ISO 8601 in UTC without a zone (`"2026-12-03T19:38:19.076249"`).
- Every text that a user sees (course names, descriptions, faculty, ...) comes in **three languages**:
  `{"en": "...", "ru": "...", "kk": "..."}`. The frontend picks one.

## 1. Connecting a frontend

1. Start the backend (see the main README): `uvicorn app.main:app --reload` in `backend/`.
2. Run the frontend on its own dev server. These origins are allowed by default (CORS):
   `http://localhost:5173` (Vite), `http://localhost:3000` (React / Next), `http://localhost:5500` (Live Server),
   and the same ports on `127.0.0.1`.
3. Another port? Put it into `backend/.env`: `CORS_ORIGINS=http://localhost:4200,http://localhost:5173`
   and restart the server.

```js
const API = "http://127.0.0.1:8000/api";

async function api(path, { method = "GET", body, token } = {}) {
  const response = await fetch(API + path, {
    method,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (response.status === 204) return null;
  const data = await response.json();
  if (!response.ok) throw data.detail;          // {code, params} - see section 4
  return data;
}

const { access_token, user } = await api("/auth/login", {
  method: "POST", body: { email: "student@kbtu.kz", password: "student123" },
});
const courses = await api("/courses?term=math&onlyAvailable=true", { token: access_token });
```

## 2. Login and roles

- `POST /api/auth/login` returns a JWT (`access_token`), valid for 30 minutes (`expires_in` in seconds).
  Send it in every other request: `Authorization: Bearer <token>`.
- Keep the token in memory or `sessionStorage`. **Never store the password.**
- After 3 wrong passwords the email is locked for 5 minutes (`429 auth.locked {seconds}`).
- `POST /api/auth/logout` revokes the token on the server.
- Three roles: `student`, `teacher`, `admin`. A wrong role gets `403 auth.denied`;
  no token / revoked token gets `401 auth.loginFirst`; an expired token gets `401 auth.sessionExpired`.

Login answer:

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800,
  "user": {"id": 1, "name": "Student Demo", "studentId": "DEMO-ST-001",
           "email": "student@kbtu.kz", "role": "student"}
}
```

## 3. Endpoints

"Who" = which role may call it. "any" = any logged-in user. "public" = no token needed.

### Service and authentication

| Method | Path | Who | Body / query | Answer |
|---|---|---|---|---|
| GET | `/` | public | | `{name, version, docs, health}` |
| GET | `/api/health` | public | | `{"status": "ok", "database": "ok"}` |
| POST | `/api/auth/register` | public | `{name, studentId, email, password}` (always creates a **student**) | `201 UserOut`; `409 auth.emailTaken / auth.idTaken` |
| POST | `/api/auth/login` | public | `{email, password}` | `TokenResponse`; `401 auth.invalid {n: attempts left}`, `429 auth.locked {seconds}` |
| POST | `/api/auth/token` | public | form fields `username`, `password` (for the Swagger "Authorize" button) | `TokenResponse` |
| GET | `/api/auth/me` | any | | `UserOut` |
| POST | `/api/auth/logout` | any | | `204` |

### Course catalogue (search)

| Method | Path | Who | Body / query | Answer |
|---|---|---|---|---|
| GET | `/api/courses` | any | query, all optional: `term` (searches code, instructor and en/ru/kk names), `category` (`cs, math, languages, physics, economics, design` or `all`), `day` (`mon`..`fri` or `all`), `instructor`, `teacherId`, `credits`, `onlyAvailable=true`, `sortBy` (`code, name, instructor, credits, seats, day`), `sortDir` (`asc, desc`), `lang` (`en, ru, kk`: language for sorting by name) | `CourseOut[]` |
| GET | `/api/courses/meta` | any | | `{categories, instructors, credits, days}` - options for filter dropdowns |
| GET | `/api/courses/{id}` | any | | `CourseOut`; `404 err.notFound` |

`CourseOut`:

```json
{
  "id": 1, "code": "CS101", "category": "cs",
  "name": {"en": "Introduction to Programming", "ru": "Введение в программирование", "kk": "Бағдарламалауға кіріспе"},
  "description": {"en": "Learn programming fundamentals...", "ru": "...", "kk": "..."},
  "instructor": "John Smith", "teacherId": 4,
  "credits": 5, "day": "mon", "start": "09:00", "end": "10:50",
  "room": {"kind": "room", "no": "301"},
  "seats": 20, "seatsLeft": 19
}
```

### Global search (courses, teachers, students)

| Method | Path | Who | Body / query | Answer |
|---|---|---|---|---|
| GET | `/api/search` | any | `q` (0-100 characters; spaces are trimmed), `lang` (`en, ru, kk`: language for sorting course names) | `SearchOut` |

One text is searched in three kinds of data, case-insensitive (also Cyrillic and Kazakh letters):

- `courses`: code, instructor, names in en/ru/kk (the same rule as `GET /api/courses?term=`);
- `teachers`: name, department and position in en/ru/kk, office, codes of their courses (no e-mail);
- `students`: name, e-mail, student ID. **Only the admin gets them**; for other roles `students` is `null`.

At most 20 results of each kind. An empty `q` returns empty lists. Without a token: `401 auth.loginFirst`; `q` longer than 100 characters: `422`.

```json
{
  "query": "smith",
  "courses": [{"id": 1, "code": "CS101", "...": "CourseOut, see above"}],
  "teachers": [{"id": 4, "name": "John Smith",
                "department": {"en": "Department of Computer Science", "ru": "...", "kk": "..."},
                "position": {"en": "Senior Lecturer", "ru": "Старший преподаватель", "kk": "Аға оқытушы"},
                "office": "301", "courses": ["CS101", "CS250"]}],
  "students": null
}
```

### Student: enrollment (current term)

The student is always taken from the token; there is no user id in these URLs.
Registrations belong to the **current term**. When the admin makes a new term current,
"My courses" starts empty and the old registrations move to the history.

| Method | Path | Who | Body / query | Answer |
|---|---|---|---|---|
| GET | `/api/me/registrations` | student | | `{courses: MyCourseOut[], count, totalCredits, term}` |
| POST | `/api/me/registrations` | student | `{courseId}` | `201 MyCourseOut`; `404 err.notFound`; `409 err.alreadyRegistered / err.noSeats / err.conflict {name, code, courseId}` |
| POST | `/api/me/registrations/check` | student | `{courseId}` | dry run of enroll: `{ok: true, seatsLeft}` or the same errors; nothing is saved |
| DELETE | `/api/me/registrations/{courseId}` | student | | `204` (also when not registered); `404 err.notFound`; `409 err.gradedCourse {code}` |
| GET | `/api/me/registrations/history` | student | | `{terms: [{term, courses: [{id, code, name, credits, registeredAt}], totalCredits}]}` - past terms, oldest first |

`MyCourseOut` = `CourseOut` + `registeredAt`. Example of `GET /api/me/registrations`:

```json
{
  "courses": [{"id": 1, "code": "CS101", "...": "...", "seatsLeft": 19, "registeredAt": "2026-12-03T19:38:19.076249"}],
  "count": 1,
  "totalCredits": 5,
  "term": {"id": 1, "year": 2026, "season": "fall", "isCurrent": true}
}
```

A time conflict:

```json
{"detail": {"code": "err.conflict",
            "params": {"name": {"en": "Calculus I", "ru": "...", "kk": "..."}, "code": "MATH101", "courseId": 2}}}
```

### Student: grades and GPA

| Method | Path | Who | Answer |
|---|---|---|---|
| GET | `/api/me/academic-profile` | student | faculty, specialty, department (3 languages), degree, studyYear, programYears, enrollmentYear, academicStatus, requiredCredits; `404 err.profileNotFound` if the admin has not filled it |
| GET | `/api/me/grades` | student | `{grades: GradeOut[], count}`, oldest term first |
| GET | `/api/me/academic-summary` | student | GPA (4.0 scale, computed on the server), credits, progress %, GPA per term, current term |

`GET /api/me/academic-summary` (demo student):

```json
{
  "gpa": 3.54, "gradedCredits": 72, "earnedCredits": 72, "requiredCredits": 130, "progressPercent": 55.4,
  "completedCourses": 20, "failedCourses": 0,
  "currentTerm": {"id": 1, "year": 2026, "season": "fall", "isCurrent": true},
  "currentTermGpa": null, "inProgressCourses": 1, "inProgressCredits": 5,
  "terms": [{"term": {"id": 2, "year": 2024, "season": "fall", "isCurrent": false},
             "gpa": 3.52, "gradedCredits": 18, "earnedCredits": 18, "courses": 5}],
  "hasDemoData": true
}
```

`gpa` is `null` (not 0) when there are no grades. Show a "demo data" label when `hasDemoData` is true.

### Teacher

| Method | Path | Who | Body / query | Answer |
|---|---|---|---|---|
| GET | `/api/teacher/courses` | teacher | | my courses, `CourseOut[]` |
| GET | `/api/teacher/profile` | teacher | | my `StaffProfileOut` (faculty, department, position, office); `404 err.profileNotFound` |
| GET | `/api/teacher/students` | teacher | `?courseId=` (optional) | `{term, courses: [{course, students: [{student, registeredAt, grade}]}]}` - students of the current term; `403 err.notYourCourse` |
| POST | `/api/teacher/grades` | teacher | `{courseId, userId, letter}` | `201`; `403 err.notYourCourse`; `404 err.notFound / err.studentNotFound`; `409 err.notRegistered / err.gradeExists {id} / err.noCurrentTerm` |
| PUT | `/api/teacher/grades/{id}` | teacher | `{letter}` | `200`; `404 err.gradeNotFound`; `403 err.notYourCourse`; `409 err.termClosed` |

Letters: `A, A-, B+, B, B-, C+, C, C-, D+, D, F`.

### Admin (admin panel)

| Method | Path | Body / query | Answer |
|---|---|---|---|
| GET | `/api/admin/users` | `?role=student\|teacher\|admin` | `UserOut[]` |
| POST | `/api/admin/users` | `{name, email, password, role, studentId?}` (studentId required for students) | `201 UserOut`; `409 auth.emailTaken / auth.idTaken` |
| GET | `/api/admin/users/{id}` | | `UserOut`; `404 err.userNotFound` |
| PUT | `/api/admin/users/{id}` | `{name, email, role, studentId?, password?}` (no password = keep the old one) | `UserOut`; `409 auth.emailTaken / auth.idTaken / err.selfRoleChange / err.teacherHasCourses / err.userHasGrades / err.userHasRegistrations` |
| DELETE | `/api/admin/users/{id}` | | `204`; `409 err.cannotDeleteSelf / err.teacherHasCourses / err.userHasGrades / err.teacherHasGrades` |
| POST | `/api/admin/courses` | `CourseIn` (below) | `201 CourseOut`; `409 err.codeTaken / err.teacherConflict / err.roomConflict`; `422 err.teacherNotFound` |
| PUT | `/api/admin/courses/{id}` | `CourseIn` (full course) | `CourseOut`; also `409 err.seatsBelowRegistered / err.studentScheduleConflict` |
| DELETE | `/api/admin/courses/{id}` | | `204`; `409 err.courseHasRegistrations {count}` (registrations of any term) |
| GET | `/api/admin/registrations` | `?termId=` (default: current term), `?courseId=`, `?userId=` | `[{id, term, student, course, registeredAt}]`; `404 err.termNotFound` |
| GET | `/api/admin/terms` | | `TermOut[]` |
| POST | `/api/admin/terms` | `{year, season, isCurrent?}` | `201 TermOut`; `409 err.termExists` |
| PUT | `/api/admin/terms/{id}/current` | | makes this term current; `404 err.termNotFound` |
| GET | `/api/admin/academic-profiles` | | all student profiles |
| GET / PUT / DELETE | `/api/admin/users/{id}/academic-profile` | PUT: `AcademicProfileIn` | PUT: `201` created / `200` replaced; `404 err.studentNotFound`, `409 err.notStudent` |
| GET | `/api/admin/staff-profiles` | | all teacher profiles |
| GET / PUT / DELETE | `/api/admin/users/{id}/staff-profile` | PUT: `{faculty?, department, position, office?}` | PUT: `201` / `200`; `404 err.userNotFound`, `409 err.notTeacher` |

`CourseIn` (all three languages are required):

```json
{
  "code": "CS305", "category": "cs",
  "name": {"en": "Databases", "ru": "Базы данных", "kk": "Деректер қоры"},
  "description": {"en": "SQL and design", "ru": "SQL и проектирование", "kk": "SQL және жобалау"},
  "teacherId": 4, "credits": 5, "day": "thu", "start": "14:00", "end": "15:50",
  "room": {"kind": "lab", "no": "204"}, "seats": 30
}
```

`StaffProfileIn`:

```json
{"faculty": {"en": "School of IT and Engineering", "ru": "Школа ИТиИ", "kk": "АТИМ"},
 "department": {"en": "Department of Computer Science", "ru": "Кафедра компьютерных наук", "kk": "Информатика кафедрасы"},
 "position": {"en": "Senior Lecturer", "ru": "Старший преподаватель", "kk": "Аға оқытушы"},
 "office": "room 412"}
```

## 4. Errors

Every error has the same shape, so the frontend needs one error handler:

```json
{"detail": {"code": "err.noSeats", "params": {}}}
```

`code` is a translation key: keep one message per code in kk / ru / en and insert `params`.
Wrong input (missing field, wrong type, extra field) is `422 err.validation {fields: [...]}`.

| Code | HTTP | Params | Meaning |
|---|---|---|---|
| `auth.invalid` | 401 | `n` | wrong email or password, `n` attempts left |
| `auth.locked` | 429 | `seconds` | too many wrong passwords, try again later |
| `auth.loginFirst` | 401 | | no token, bad token or logged out |
| `auth.sessionExpired` | 401 | | token expired, log in again |
| `auth.denied` | 403 | | this role may not do it |
| `auth.emailTaken` | 409 | | email already used |
| `auth.idTaken` | 409 | | student ID already used |
| `err.validation` | 422 | `fields` | wrong request body or query |
| `err.apiNotFound` | 404 | `path` | no such API URL |
| `err.notFound` | 404 | `id` | course not found |
| `err.userNotFound` | 404 | `id` | account not found |
| `err.studentNotFound` | 404 | `id` | student not found |
| `err.teacherNotFound` | 422 | `teacherId` | `teacherId` is not a teacher account |
| `err.termNotFound` | 404 | `id` | term not found |
| `err.gradeNotFound` | 404 | `id` | grade not found |
| `err.profileNotFound` | 404 | `id` (staff only) | profile not filled yet |
| `err.alreadyRegistered` | 409 | | already enrolled in this course (this term) |
| `err.noSeats` | 409 | | the course is full |
| `err.conflict` | 409 | `name, code, courseId` | time clash with another of my courses |
| `err.gradedCourse` | 409 | `code` | a course with a final grade cannot be dropped |
| `err.codeTaken` | 409 | `code` | course code already used |
| `err.teacherConflict` | 409 | `code` | the teacher has another course at that time |
| `err.roomConflict` | 409 | `code` | the room is busy at that time |
| `err.seatsBelowRegistered` | 409 | `registered` | fewer seats than students already enrolled |
| `err.studentScheduleConflict` | 409 | `count` | moving the course would clash for enrolled students |
| `err.courseHasRegistrations` | 409 | `count` | the course has registrations, cannot delete |
| `err.notYourCourse` | 403 | `code` | a teacher acting on someone else's course |
| `err.notRegistered` | 409 | `code` | the student is not enrolled in this course this term |
| `err.gradeExists` | 409 | `id` | grade already given (use PUT to change it) |
| `err.noCurrentTerm` | 409 | | no current term, grading is closed |
| `err.termClosed` | 409 | `code` | grades of past terms cannot change |
| `err.termExists` | 409 | `year, season` | this term already exists |
| `err.notStudent` | 409 | `id` | academic profiles are for students only |
| `err.notTeacher` | 409 | `id` | staff profiles are for teachers only |
| `err.selfRoleChange` | 409 | | an admin cannot remove their own admin role |
| `err.cannotDeleteSelf` | 409 | | an admin cannot delete their own account |
| `err.teacherHasCourses` | 409 | `count` | reassign the teacher's courses first |
| `err.teacherHasGrades` | 409 | `count` | the teacher gave grades, the account is kept |
| `err.userHasGrades` | 409 | `count` | the student has official grades |
| `err.userHasRegistrations` | 409 | `count` | the student is enrolled in courses |

## 5. Demo accounts

After `python -m app.seed` (and `python -m app.seed_demo_academic` for grades and profiles):

| Role | Email | Password |
|---|---|---|
| Student (with demo grades) | `student@kbtu.kz` | `student123` |
| Teacher without courses | `teacher@kbtu.kz` | `teacher123` |
| Teacher of CS101 | `john.smith@kbtu.kz` | `teacher123` |
| Admin | `admin@kbtu.kz` | `admin123` |

All demo data is fake and only for local testing. See [../seed/README.md](../seed/README.md).
