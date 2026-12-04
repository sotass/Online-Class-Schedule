# Architecture

```
New frontend (separate project,            FastAPI backend (backend/app)                SQLite
 e.g. Vite on localhost:5173)                                                         (backend/kbtu.db)
        |                         routers/   -> check JWT and role (deps.py)                 ^
        |  HTTPS/HTTP + JSON      services/  -> business rules (enrollment, grades, ...)     |
        +------------------------>models.py  -> SQLAlchemy ORM --------------------------->+
           Authorization: Bearer  errors.py  -> one error format {code, params}
           CORS: only listed origins
```

| Layer | Folder | What it does |
|---|---|---|
| Routers | `backend/app/routers/` | URLs under `/api`, input validation (Pydantic `schemas.py`), role check |
| Dependencies | `backend/app/deps.py` | reads the JWT, refuses revoked / expired tokens, `require_student / teacher / admin` |
| Services | `backend/app/services/` | the rules: seats and time conflicts, terms, grades and GPA, admin rules |
| Pure logic | `enrollment.py`, `catalog.py`, `lockout.py`, `grading.py` | functions without a database, tested directly |
| Models | `backend/app/models.py` | 9 tables with PK, FK, UNIQUE and CHECK constraints (see `docs/diagrams/`) |
| Config | `backend/app/config.py`, `backend/.env` | `SECRET_KEY` (required), token time, lockout, database, CORS |

## Security

- Passwords: PBKDF2-HMAC-SHA256, 600 000 iterations, random salt; never stored or returned in plain text.
- Login: JWT (HS256) for 30 minutes; logout puts the token id into `revoked_tokens`.
- Brute force: 3 wrong passwords lock the email for 5 minutes (also for unknown emails, same timing).
- Roles: every `/api/admin/...` route needs `admin`, `/api/teacher/...` needs `teacher`,
  `/api/me/...` needs `student`. The student id is always taken from the token, never from the request.
- Input: strict schemas, unknown fields are refused (`422`), so `{"role": "admin"}` in a registration does not work.
- Secrets: only in `backend/.env` (in `.gitignore`); the server does not start without a strong `SECRET_KEY`.
- CORS: only the frontend dev-server origins from `CORS_ORIGINS`.

## Enrollment without double booking

`POST /api/me/registrations` first checks the rules in Python to give a clear error, then runs
**one** SQL statement (`ENROLL_SQL`) that checks the role, the free seats and the time conflicts of the
current term and inserts the row. SQLite runs it under its write lock, so two students can never take
the last seat at the same time (`tests/test_enrollment_sql.py`: 60 parallel requests on 10 seats; `test_enrollment_concurrency.py`).
