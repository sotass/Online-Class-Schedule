# Competitor analysis and SWOT

## Competitors

| Competitor | What they do well | Weak points | How we are different |
|---|---|---|---|
| **Univer / Platonus** (university information systems used in Kazakhstan, including KBTU's registration portal) | Official data: transcript, grades, real registration; used by the whole university | Heavy interface, slow during registration week, conflicts and full sections are often found only after trying; little help in choosing | Light API for searching, filtering and enrolling; time conflict and free seats are checked before and during enrollment; history per term; KZ/RU/EN in every answer |
| **Moodle** (learning management system) | Course materials, assignments, grades, very flexible, open source | Not made for choosing courses or building a timetable; no conflict check between different courses | Focused on the timetable, registration and final grades; the student sees courses, credits and GPA in one place |
| **Google Calendar / Google Classroom** | Familiar, fast, works on every phone, shared calendars | Knows nothing about seats, credits, terms or the official KBTU schedule; students must enter classes by hand | The official schedule comes from the university database; enrollment, seats, credits and GPA are counted automatically |

## SWOT

| | |
|---|---|
| **Strengths** <br>- Server checks time conflicts and free seats in one atomic SQL statement (no double booking) <br>- Registrations per term with history; grades and GPA computed on the server <br>- Security: PBKDF2 password hashes, JWT, lockout after 3 failed logins, logout revokes the token, role-based access, protection of data with history <br>- All data in three languages (KZ, RU, EN) <br>- 580+ automated tests that run in about 2 minutes <br>- Clean JSON API with a full reference (`docs/API.md`), so any frontend can use it | **Weaknesses** <br>- No user interface at the moment: the old frontend was removed, the new one is in progress <br>- SQLite: fine for a demo, not for thousands of students at the same moment <br>- Grades of past terms are demo data, not from a real university system <br>- No email notifications, no prerequisites check, no waiting list |
| **Opportunities** <br>- New frontend (web and mobile) on top of the same API <br>- Connect to official KBTU data (Univer / Platonus export or API) <br>- Waiting list when a course is full; reminders before classes <br>- Use the same system in other universities | **Threats** <br>- The university already has an official system, so students may not switch <br>- Personal data (student ID, email, grades) must be protected: a leak would be serious <br>- High load during registration week <br>- Wrong or old schedule data would make students trust the system less |
