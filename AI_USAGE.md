# AI usage

We used AI tools as helpers. Every piece of AI output was read, run and tested by
the team member who used it, and that person can explain it. AI never had access
to real passwords or keys: we only used demo accounts from the seed.

## Tools

| Tool | Who used it (student ID) | Used for |
|---|---|---|
| Claude (Anthropic, chat and Claude Code) | 24B032133, 24B031712, 24B031586 | backend structure and tests, registrations per term and the database migration, faster tests, use-case and ER diagrams, connecting the new frontend to the API and the admin panel, the global search, first drafts of docs |
| ChatGPT (OpenAI) | 24B032133, 24B031586, 24B031606, 23B031864 | explaining database seeding, ideas for CRUD and seed tests, debugging, frontend layout and CSS ideas, animations and the 3D campus model (Three.js), translations KZ/RU/EN, explaining JWT, CORS and security topics |
| DeepSeek | 24B031606, 23B031864 | SQL questions, explaining errors, test ideas |

## What we used AI for and what we checked or changed

| Task | AI tool | What AI gave us | What we checked or changed |
|---|---|---|---|
| Backend skeleton (FastAPI routers, SQLAlchemy models) | Claude | First version of models, routers and services | We checked every table against our design, added CHECK constraints, ON DELETE RESTRICT/CASCADE/SET NULL and the UNIQUE rules ourselves; ran `pytest` |
| Enrollment rule (seats + time conflict) | Claude | Idea to do the check and the insert in one SQL statement | We wrote tests for 60 students taking 10 seats at the same time and for back-to-back classes (10:50 end / 11:00 start is allowed) |
| Registrations per term (stage 3) | Claude | `term_id` column, filters for the current term, rebuild of the old `registrations` table | We wrote tests for the new term, history, freed seats and an old stage 2 database; one old test had to be changed because enrolling now creates the current term |
| Faster tests (stage 3) | Claude | Reuse one real password hash per password in the tests | We checked that the app itself is not changed and that `test_security.py` still uses the real 600 000-iteration hashing; full run went from about 3.5 hours to about 2.5 minutes |
| Password security | ChatGPT, Claude | Explanation of PBKDF2, JWT, lockout | We chose 600 000 PBKDF2 iterations (OWASP), made `SECRET_KEY` required (no default key), checked that the plain password is never stored (`test_security.py`) |
| Admin user management (stage 3) | Claude, ChatGPT | First version of update / delete | We added the rules ourselves: an admin cannot delete themselves, a teacher with courses or a student with grades is kept; each rule has a test |
| Translations KZ / RU / EN | ChatGPT | Translation of course names, departments, positions | Native speakers in the team corrected the Kazakh and Russian texts |
| Use-case and ER diagrams | Claude | Mermaid / SVG drafts | We compared every table, key and use case with `models.py` and the API routes and removed use cases that the system does not have |
| Aim, objectives, competitors, SWOT | Claude, DeepSeek | First drafts | We rewrote them for KBTU, kept only real competitors and made every objective checkable |
| API reference for the new frontend | Claude | Draft of `docs/API.md` | Every example answer was taken from a real run of the server; every error code was checked in the code |
| New frontend design (stage 3) | ChatGPT, Claude | Ideas for the layout, CSS (light and dark theme), page animations and the Three.js 3D campus model | We built the pages ourselves and checked every page in the browser in 3 languages and in both themes |
| Connecting the frontend to the API (stage 3) | Claude | Replace the hardcoded courses, demo users and `localStorage` with requests to the API; first version of the admin page | We removed the plaintext demo passwords from the browser code, checked in the browser: login and lockout, enroll and cancel (free seats change), time conflict, logout (old token gets 401), student dashboard, admin create / edit / delete; every error is shown in 3 languages |
| Global search over courses, teachers and students (final) | Claude (Claude Code) | First version of `GET /api/search`, the search page and its tests | We decided that only admins get students (personal data) and that teachers are shown without e-mail; checked it in the browser as student, teacher and admin in 3 languages; demo offices are stored as a number so no English word is left in KZ/RU; full test run: 598 passed |
| SQL and test ideas | DeepSeek | Example queries, list of test cases | We kept only tests that match our rules and wrote them in pytest |

## What we did not let AI do

- No AI-generated code was added without running all tests.
- AI did not decide the business rules (fixed schedule per course, 3 login attempts,
  5-minute lock, which data may be deleted): the team decided them.
- No real personal data or secrets were pasted into AI tools.

## What we learned

- AI often gives code that "looks right" but breaks something else (a merge once silently removed
  the frontend's API connection; a term change broke an old test). Automated tests caught it.
- It is faster to ask AI for an explanation and then write the code ourselves
  than to copy large pieces we do not understand.
