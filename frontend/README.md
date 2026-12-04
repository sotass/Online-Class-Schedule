# Frontend (HTML / CSS / JavaScript)

The user interface of Online Class Schedule. Plain HTML, CSS and JavaScript, no build step.
All data comes from the backend JSON API ([../docs/API.md](../docs/API.md)).

## How to run

1. Start the backend first (see the main README): in `backend/` run `uvicorn app.main:app --reload`.
2. Serve this folder on port **5500** (this port is allowed by the backend CORS settings):

   ```powershell
   cd frontend
   python -m http.server 5500
   ```

   or open `index.html` with the VS Code "Live Server" extension (it also uses port 5500).
3. Open <http://localhost:5500> and log in with a demo account, for example `student@kbtu.kz` / `student123`
   or `admin@kbtu.kz` / `admin123` (all accounts: [../seed/README.md](../seed/README.md)).

The backend address is set in [js/config.js](js/config.js) (`http://127.0.0.1:8000/api`).

## Files

| File | What it does |
|---|---|
| `index.html` | the only page; loads the scripts below in order |
| `js/config.js` | address of the backend API |
| `js/http.js` | `ApiClient`: every request to the API, JWT in `sessionStorage`, one error format |
| `js/i18n.js` | translations KK / RU / EN, language switch |
| `js/auth.js` | log in / register / log out through `/api/auth/...`; no passwords in the browser |
| `js/api.js` | `CourseAPI`: catalogue, search and filters, enroll / cancel through `/api/courses` and `/api/me/registrations` |
| `js/app.js` | pages: home, all courses, course details, my courses, university schedule |
| `js/student.js` | student dashboard: GPA, credits, transcript from `/api/me/...`; teacher profile from `/api/teacher/profile` |
| `js/admin.js` | admin panel: users, courses, registrations through `/api/admin/...` (role `admin` only) |
| `js/cube-wave.js`, `js/campus-model.js`, `js/campus-source.mjs` | animations and the 3D campus model (Three.js) |
| `css/style.css` | all styles, light and dark theme |
| `assets/` | KBTU logo and photos |

## Security

- Passwords are checked only on the server; the browser stores only the access token
  (in `sessionStorage`, it disappears when the tab is closed).
- Free seats, time conflicts, roles and the login lockout are decided by the server.
  The page only shows the translated error code the server returns.
