# Online Class Schedule (KBTU)

| | |
|---|---|
| **Lecture** | Friday 13:00-16:00 |
| **Group number and name** | 9, 67 Prompts Later |
| **Team number** | 9 |
| **Project name** | Online Class Schedule |

## Team

| Student ID | GitHub username | Contribution |
|---|---|---|
| 24B032133 | [Nurzhan2007](https://github.com/Nurzhan2007) | Database tables and SQLAlchemy models, database integration and CRUD tests, API response-time and many-requests tests; stage 3: teacher staff profile (table, API, tests), README and `seed/` |
| 24B031712 | [sotass](https://github.com/sotass) | Primary and foreign keys and relations of all tables, database tests, backend and frontend test reports, browser tests; stage 3: registrations per term (new FK, migration of old databases, tests), test run about 80 times faster, use-case and ER diagrams, connecting the new frontend to the API (login with JWT, enrollment, student dashboard, admin panel) and browser tests |
| 24B031606 | [papajan7](https://github.com/papajan7) | Architecture, security (login, JWT, lockout, role-based access), backend-frontend integration and integration testing; stage 3: pure API with CORS for the new frontend, admin user management with data protection rules (tests), `docs/architecture.md` |
| 24B031586 | [aitali021](https://github.com/aitali021) | Frontend (pages, registration, catalogue, filters, three languages, mobile version, Student Dashboard), more demo users with details; stage 3: the new frontend (`frontend/`: pages, design, light and dark theme, three languages, 3D campus model, animations), course search and filters (`catalog.py`), API reference for the new frontend (`docs/API.md`), demo staff profiles, `AI_USAGE.md` |
| 23B031864 | [01prostoi77](https://github.com/01prostoi77) | SQL request tests (room and time conflicts), backend tests report, server setup; stage 3: term rules in the atomic enrollment SQL (tests), aim and objectives, competitors and SWOT |

## What the system does

A system for KBTU course registration. Students search the official course catalogue and the teachers,
see free seats and the weekly timetable, and enroll in courses of the current term. The server
refuses an enrollment when the course is full or overlaps in time with the student's other
courses. Teachers see their students and give final grades; students see their grades and GPA.
Administrators manage courses, users, terms and profiles. Every name and description is stored
in Kazakh, Russian and English.

The repository has two parts: the **backend** (`backend/`), a JSON REST API, and the **frontend**
(`frontend/`), plain HTML, CSS and JavaScript that gets all data from this API ([docs/API.md](docs/API.md)).

**Stack:** Python 3.10+ · FastAPI · SQLAlchemy 2 · SQLite · JWT (PyJWT) · PBKDF2 · pytest

```
Frontend (frontend/, localhost:5500)  --HTTP JSON + JWT-->  FastAPI (backend/app)  --SQLAlchemy-->  SQLite (backend/kbtu.db)
```

## Demo components

| Component | Status | Where in the code |
|---|---|---|
| 5+ functions | Works | register / log in / log out with lockout ([auth.py](backend/app/routers/auth.py)); course catalogue ([courses.py](backend/app/routers/courses.py)); enroll / cancel / my courses / history with seat and time-conflict check ([me.py](backend/app/routers/me.py), [enrollment.py](backend/app/services/enrollment.py)); grades and GPA ([academics.py](backend/app/routers/academics.py)); teacher grading ([teacher.py](backend/app/routers/teacher.py)) |
| Multi-language | Works | the whole interface switches KK / RU / EN ([i18n.js](frontend/js/i18n.js)); course names, descriptions, faculties, departments and positions are stored and returned in EN / RU / KK; errors are translation codes ([docs/API.md](docs/API.md) section 4) |
| Search | Works | **"Search" page: one box, three kinds of data** ([search.js](frontend/js/search.js)); `GET /api/search?q=...` finds **courses** (code, instructor, names in 3 languages), **teachers** (name, department, position, office, course codes) and, for the admin only, **students** (name, e-mail, student ID): [search.py](backend/app/services/search.py). Case does not matter, also for Kazakh and Russian letters. The "All courses" page also has a search box with filters (category, day, instructor, credits, only free seats) and sorting: [catalog.py](backend/app/services/catalog.py) |
| Admin panel | Works | "Admin" page, only for the admin: users, courses, registrations ([admin.js](frontend/js/admin.js)); `/api/admin/...`: courses, users (create / edit / delete), terms, student and staff profiles, all registrations: [admin.py](backend/app/routers/admin.py), [users.py](backend/app/services/users.py); only role `admin`, others get 403 |

Every component can be shown in the browser (frontend) and also in Swagger: <http://127.0.0.1:8000/api/docs> (button **Authorize**).

## How to run (Windows PowerShell)

Requirements: Python 3.10 or newer (`python --version`). SQLite is built into Python.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # if blocked: Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
pip install -r requirements.txt

Copy-Item ..\.env.example .env
python -c "import secrets; print(secrets.token_hex(32))"   # paste the result into SECRET_KEY= in .env
notepad .env

python -m app.seed                    # tables, 21 courses, demo accounts, current term
python -m app.seed_demo_academic      # optional: demo grades, GPA and profiles
uvicorn app.main:app --reload
```

- API documentation (try every request): <http://127.0.0.1:8000/api/docs>
- Health check: <http://127.0.0.1:8000/api/health>

macOS / Linux: the same steps with `source .venv/bin/activate` and `cp ../.env.example .env`.

### Frontend

Keep the backend running and open a second terminal:

```powershell
cd frontend
python -m http.server 5500
```

Open <http://localhost:5500> and log in with a demo account below. The VS Code "Live Server" extension
(port 5500) also works. The backend address is in [frontend/js/config.js](frontend/js/config.js).
More: [frontend/README.md](frontend/README.md).

### Demo accounts (demo data only, no real people)

| Role | Email | Password |
|---|---|---|
| Student | `student@kbtu.kz` | `student123` |
| Teacher of CS101 | `john.smith@kbtu.kz` | `teacher123` |
| Admin | `admin@kbtu.kz` | `admin123` |

Passwords are stored only as PBKDF2 hashes. All accounts: [seed/README.md](seed/README.md).

### Tests

```powershell
cd backend
pytest            # 598 tests, about 2-4 minutes
```

## Repository structure

| Required | Where it is |
|---|---|
| `src/` (code) | [backend/app/](backend/app/) - the server code (routers, services, models); [frontend/](frontend/) - the user interface (HTML, CSS, JavaScript) |
| `seed/` | [seed/](seed/) - demo data export and how it is loaded (`python -m app.seed`) |
| `docs/` | [aim and objectives](docs/aim_objectives.md), [competitors and SWOT](docs/competitors_swot.md), [use-case and ER diagrams](docs/diagrams/README.md), [architecture](docs/architecture.md), [API reference](docs/API.md) |
| `.env.example` | [.env.example](.env.example) (copy to `backend/.env`; the same file is in `backend/`) |
| `.gitignore` | [.gitignore](.gitignore) |
| `AI_USAGE.md` | [AI_USAGE.md](AI_USAGE.md) |
| Tests | [backend/tests/](backend/tests/) |

No passwords or keys are in the repository: `.env` and database files are in `.gitignore`.
More backend details (manual checks, database rules, stage history): [backend/README.md](backend/README.md).
