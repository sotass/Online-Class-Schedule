# Competitor analysis and SWOT

## Competitors

| Competitor | What they do well | Weak points | How we are different |
|---|---|---|---|
| **Univer / Platonus** (university information systems used in Kazakhstan, including KBTU's registration portal) | Official data: transcript, grades, real registration; used by the whole university | Heavy interface, slow during registration week, conflicts and full sections are often found only after trying; little help in choosing | Light API for searching, filtering and enrolling; time conflict and free seats are checked before and during enrollment; history per term; KZ/RU/EN in every answer |
| **Moodle** (learning management system) | Course materials, assignments, grades, very flexible, open source | Not made for choosing courses or building a timetable; no conflict check between different courses | Focused on the timetable, registration and final grades; the student sees courses, credits and GPA in one place |
| **Google Calendar / Google Classroom** | Familiar, fast, works on every phone, shared calendars | Knows nothing about seats, credits, terms or the official KBTU schedule; students must enter classes by hand | The official schedule comes from the university database; enrollment, seats, credits and GPA are counted automatically |

### Comparison by criteria

| Criterion | Univer / Platonus | Moodle | Google Calendar / Classroom | **Our system** |
|---|---|---|---|---|
| Course registration with free seats | yes | no | no | **yes** |
| Time conflict checked before the enrollment is saved | conflicts are often found only after trying | no | no | **yes, in one atomic SQL statement** |
| One search for courses and teachers | separate pages | courses only | no | **yes (and students for the admin)** |
| Grades and GPA in one place | yes | grades, no GPA | grades in Classroom, no GPA | **yes** |
| Interface in Kazakh, Russian and English | yes | yes | yes | **yes, also all course data** |
| Open API that another app can use | no | yes (web services) | yes (Google API) | **yes (`docs/API.md`)** |
| Official KBTU data | yes | partly (course pages) | no | **no: 21 catalogue courses as demo data** |

## SWOT

| | |
|---|---|
| **Strengths** <br>- Server checks time conflicts and free seats in one atomic SQL statement (no double booking) <br>- Registrations per term with history; grades and GPA computed on the server <br>- Security: PBKDF2 password hashes, JWT, lockout after 3 failed logins, logout revokes the token, role-based access, protection of data with history <br>- All data in three languages (KZ, RU, EN) <br>- One search over courses, teachers and (for the admin) students <br>- 598 automated tests that run in about 3 minutes <br>- Clean JSON API with a full reference (`docs/API.md`), so any frontend can use it | **Weaknesses** <br>- Teachers give grades through the API only: the website has no grading page yet <br>- SQLite: fine for a demo, not for thousands of students at the same moment <br>- Grades of past terms are demo data, not from a real university system <br>- No email notifications, no prerequisites check, no waiting list |
| **Opportunities** <br>- A mobile app on top of the same API <br>- Connect to official KBTU data (Univer / Platonus export or API) <br>- Waiting list when a course is full; reminders before classes <br>- Use the same system in other universities | **Threats** <br>- The university already has an official system, so students may not switch <br>- Personal data (student ID, email, grades) must be protected: a leak would be serious <br>- High load during registration week <br>- Wrong or old schedule data would make students trust the system less |

## Decision

**We continue the project as a registration helper next to the official system, not as a replacement.**

- **Use the strengths against the competitors' weak points:** Univer / Platonus often shows a conflict or a full
  course only after the student tries; our server checks seats and time before anything is saved, and the search
  finds courses and teachers in KZ / RU / EN in one place.
- **Answer the threats:** personal data is protected by roles (students are visible only to the admin), password
  hashes and token revocation; for high load in registration week the next step is PostgreSQL instead of SQLite.
- **Next steps:** import the official KBTU timetable instead of demo data, add a grading page for teachers and a
  waiting list for full courses.
