# Seed (demo data)

All data here is **demo data**. The people are not real and the passwords are only for local testing.

| File | Content |
|---|---|
| `courses.json` | the 21 demo courses: code, category, names and descriptions in EN / RU / KK, teacher, credits, day, time, room, seats |
| `demo_accounts.json` | 24 demo accounts: 1 admin, 6 students, 17 teachers, with their demo passwords |

## How the data gets into the database

The JSON files are an export for reading. The server loads the same data from Python files:

```powershell
cd backend
python -m app.seed                  # tables, 3 demo accounts, 16 teachers, 21 courses, current term
python -m app.seed_demo_academic    # optional: 5 more demo students, grades, GPA, student and staff profiles
```

Output of `python -m app.seed` on an empty database:

```
Created: 3 demo accounts, 16 teacher accounts, 21 courses.
In database: 19 users, 21 courses. Current term: fall 2026.
```

- Running it again creates nothing and changes nothing (safe to repeat).
- Passwords are saved only as PBKDF2-SHA256 hashes (600 000 iterations), never as plain text.
- Demo grades and profiles are marked `isDemo: true` / `source: "demo"` in the API.
- To start again from zero: stop the server, delete `backend/kbtu.db`, run the seed again.

| Source file | What it holds |
|---|---|
| `backend/app/seed_data.py` | 21 courses and 16 teachers |
| `backend/app/seed.py` | 3 demo accounts (student, teacher, admin) and the seeding logic |
| `backend/app/seed_demo_academic.py` | demo students, profiles, grades, staff profiles |

## Demo accounts

| Role | Email | Password |
|---|---|---|
| Admin | `admin@kbtu.kz` | `admin123` |
| Student | `student@kbtu.kz` | `student123` |
| Students with grades (after `seed_demo_academic`) | `a.sadvakassova@kbtu.kz`, `m.zhaksybekova@kbtu.kz`, `a.kim@kbtu.kz`, `d.omarov@kbtu.kz`, `a.tleuov@kbtu.kz` | `student123` |
| Teacher without courses | `teacher@kbtu.kz` | `teacher123` |
| Teachers of the 21 courses | `john.smith@kbtu.kz`, `timur.akhmetov@kbtu.kz`, ... (see `demo_accounts.json`) | `teacher123` |
