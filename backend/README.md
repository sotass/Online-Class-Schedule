# KBTU University Information System — Backend

FastAPI + SQLite + SQLAlchemy + JWT. Чистый JSON API под `/api`: фронтенд — отдельный проект,
который обращается к этому API (адреса его dev-сервера разрешены в `CORS_ORIGINS`).
Полный справочник для фронтенда: [../docs/API.md](../docs/API.md).

> Статус: **Этап 3** — старый фронтенд удалён (будет новый), записи на курсы привязаны к семестру
> (история прошлых семестров), профиль преподавателя, расширенная админка (изменение и удаление
> пользователей, обзор всех записей). Этап 2: профили студентов, семестры, оценки, GPA.
> Этапы 1–5 «Фазы»: аутентификация (PBKDF2, JWT, блокировка, отзыв токенов, RBAC), курсы,
> запись с проверкой мест и пересечений.

## Требования

- Windows 10/11, PowerShell
- Python 3.10 или новее (`python --version`). При установке Python отметьте «Add python.exe to PATH».

## 1. Установка (Windows PowerShell)

Все команды выполняются из папки `backend`:

```powershell
cd путь\к\KBTU-University-Information-System\backend

python -m venv .venv

# Если PowerShell пишет "running scripts is disabled", сначала выполните
# (разрешение действует только для текущего окна):
#   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
pip install -r requirements.txt
```

После активации в начале строки появится `(.venv)`. В каждом новом окне PowerShell
окружение нужно активировать заново.

> Обновляетесь с Фазы 1? Повторите `pip install -r requirements.txt` — добавлены
> `PyJWT` и `python-multipart`.

## 2. Настройка окружения

```powershell
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
notepad .env
```

Вставьте сгенерированную строку в `SECRET_KEY=` и сохраните файл.

**`SECRET_KEY` обязателен.** Без него (или если он короче 32 символов) сервер
не запустится и напишет, как сгенерировать ключ. Запасного «ключа по умолчанию»
нет намеренно: иначе любой мог бы подделать токен администратора.

| Переменная | По умолчанию | Назначение |
|---|---|---|
| `SECRET_KEY` | — (обязательно, ≥ 32 символов) | ключ подписи JWT |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 30 | срок действия входа |
| `MAX_LOGIN_ATTEMPTS` | 3 | неверных паролей подряд до блокировки |
| `LOCKOUT_MINUTES` | 5 | длительность блокировки |
| `DATABASE_URL` | `backend/kbtu.db` | путь к SQLite |
| `CORS_ORIGINS` | порт 5500 | нужен только для Live Server |

## 3. Инициализация базы данных

```powershell
python -m app.seed
```

Создаёт таблицы и заполняет базу:

- 3 демо-аккаунта из исходного фронтенда (пароли хранятся только как хеши):

  | Email | Пароль | Роль |
  |---|---|---|
  | student@kbtu.kz | student123 | student |
  | teacher@kbtu.kz | teacher123 | teacher (без курсов) |
  | admin@kbtu.kz | admin123 | admin |

- 16 аккаунтов преподавателей — по одному на каждого преподавателя из исходных курсов,
  email вида `имя.фамилия@kbtu.kz` (`john.smith@kbtu.kz`, `issabek.a@kbtu.kz`, …),
  демо-пароль `teacher123`;
- 21 исходный курс из `js/api.js` с теми же id (1–21), кодами, текстами на трёх языках,
  кредитами, днями, временем, аудиториями и количеством мест; каждый курс привязан
  к аккаунту своего преподавателя.

Ожидаемый вывод при первом запуске:

```
Created: 3 demo accounts, 16 teacher accounts, 21 courses.
In database: 19 users, 21 courses.
```

Команду можно запускать повторно: пользователи сравниваются по email, курсы — по коду;
создаётся только то, чего не хватает, ничего не дублируется и **не перезаписывается**
(изменения администратора сохраняются). Повторный запуск: `Created: 0 ..., 0 ..., 0 courses.`

> Обновляетесь с Фазы 2? Существующую `kbtu.db` удалять не нужно: просто снова выполните
> `python -m app.seed` — будут созданы новые таблицы, преподаватели и курсы.

Начать с чистой базы: `Remove-Item kbtu.db; python -m app.seed`.

## 4. Запуск

```powershell
uvicorn app.main:app --reload
```

- API: <http://127.0.0.1:8000> (корень отвечает JSON со ссылкой на документацию)
- Документация API (Swagger): <http://127.0.0.1:8000/api/docs>
  — кнопка **Authorize**: в поле `username` введите email, затем `password`.
- Проверка работоспособности: <http://127.0.0.1:8000/api/health>

Остановить сервер: `Ctrl+C`.

## 5. Автоматические тесты

```powershell
pytest
```

Тесты используют временную базу и не трогают `kbtu.db`.
Ожидаемый результат (финал): **598 passed** без ошибок и пропусков, примерно за 2–4 минуты.

Ускорение тестов (Этап 3): раньше каждый тест с заполненной базой заново хешировал пароли
19 аккаунтов (PBKDF2, 600 000 итераций, ~0,7 с на хеш), и полный прогон шёл больше 3 часов.
Теперь `tests/conftest.py` хеширует каждый одинаковый пароль один раз за прогон и переиспользует
настоящий хеш. Приложение не меняется; `test_security.py` по-прежнему проверяет настоящую функцию.

| Файл | Что проверяет |
|---|---|
| `test_config.py` | настройки, обязательный и достаточно длинный `SECRET_KEY` |
| `test_security.py` | PBKDF2 (600 000 итераций, уникальная соль), JWT, подделка/истечение токенов |
| `test_schemas.py` | проверка входных данных, запрет выбора роли при регистрации |
| `test_lockout_rules.py` | правила блокировки как чистые функции |
| `test_auth_api.py` | регистрация, вход, `/me`, выход и отзыв токена |
| `test_lockout_api.py` | реальная блокировка через API и базу данных |
| `test_rbac.py` | матрица прав student / teacher / admin, admin-эндпоинты |
| `test_seed.py` | демо-аккаунты |
| `test_app.py` | health-check, корень API, фронтенд больше не раздаётся, CORS для dev-серверов фронтенда |
| `test_seed_data.py` | данные seed **полностью совпадают** (каждое поле каждого курса) с исходным массивом `COURSES` старого фронтенда (копия в `tests/fixtures/`, проверка SHA-256) |
| `test_catalog.py` | поиск (в т.ч. кириллица и казахский), фильтры, сортировка, казахский алфавит |
| `test_search.py` | общий поиск: курсы, преподаватели, студенты только для админа, пустой и слишком длинный запрос |
| `test_course_schemas.py` | проверка данных курса для администратора |
| `test_courses_api.py` | каталог через API: 21 курс без изменений, связь с преподавателями, фильтры, места |
| `test_admin_courses.py` | создание / изменение / удаление курсов, конфликты расписания, права |
| `test_course_constraints.py` | ограничения базы данных (CHECK, UNIQUE, внешние ключи) |
| `test_teacher_courses.py` | каждый из 16 преподавателей видит ровно свои курсы |
| `test_seed_courses.py` | идемпотентность seed, сохранение id, изменения администратора не затираются |
| `test_enrollment_rules.py` | правила записи; смежные занятия (10:00 / 10:00) не пересекаются; конфликты исходного расписания |
| `test_enrollment_sql.py` | атомарный SQL записи на настоящем SQLite, в т.ч. 60 параллельных запросов на 10 мест |
| `test_enrollment_api.py` | все эндпоинты `/api/me/registrations`, права, «только свои записи», ошибки |
| `test_enrollment_concurrency.py` | параллельная запись через сервис и SQLAlchemy: нет переполнения, дублей и конфликтов |
| `test_grading.py` | шкала оценок, GPA, округление (Этап 2) |
| `test_academic_api.py` | профили, семестры, оценки, GPA, права (Этап 2) |
| `test_registration_terms.py` | записи по семестрам: история, места и конфликты только текущего семестра, миграция старой базы (Этап 3) |
| `test_staff_profiles.py` | профиль преподавателя: создание, чтение, права, демо-данные (Этап 3) |
| `test_admin_users.py` | админ: изменение и удаление пользователей, защита данных, обзор записей (Этап 3) |

## 6. Ручная проверка из PowerShell

Сервер должен быть запущен (шаг 4). Откройте второе окно PowerShell:

```powershell
$api = "http://127.0.0.1:8000/api"

# Вход
$body = @{ email = "student@kbtu.kz"; password = "student123" } | ConvertTo-Json
$login = Invoke-RestMethod -Method Post -Uri "$api/auth/login" -ContentType "application/json" -Body $body
$login.user
$headers = @{ Authorization = "Bearer $($login.access_token)" }

# Текущий пользователь
Invoke-RestMethod -Uri "$api/auth/me" -Headers $headers

# Студенту запрещён admin-эндпоинт (ожидается 403 auth.denied)
try { Invoke-RestMethod -Uri "$api/admin/users" -Headers $headers }
catch { "$($_.Exception.Response.StatusCode.value__) $($_.ErrorDetails.Message)" }

# Выход: токен отзывается, повторный запрос даёт 401
Invoke-RestMethod -Method Post -Uri "$api/auth/logout" -Headers $headers
try { Invoke-RestMethod -Uri "$api/auth/me" -Headers $headers }
catch { "$($_.Exception.Response.StatusCode.value__) $($_.ErrorDetails.Message)" }
```

Демонстрация блокировки (после неё аккаунт студента заблокирован на 5 минут):

```powershell
$bad = @{ email = "student@kbtu.kz"; password = "wrong" } | ConvertTo-Json
1..4 | ForEach-Object {
    try { Invoke-RestMethod -Method Post -Uri "$api/auth/login" -ContentType "application/json" -Body $bad }
    catch { "$($_.Exception.Response.StatusCode.value__) $($_.ErrorDetails.Message)" }
}
# 401 ... "n":2 / 401 ... "n":1 / 429 ... "seconds":300 / 429 ... (идёт отсчёт)
```

Курсы (Фаза 3). Войдите заново под администратором, если выполнили выход выше:

```powershell
$body = @{ email = "admin@kbtu.kz"; password = "admin123" } | ConvertTo-Json
$admin = @{ Authorization = "Bearer $((Invoke-RestMethod -Method Post -Uri "$api/auth/login" -ContentType "application/json" -Body $body).access_token)" }

# Все курсы: 21
(Invoke-RestMethod -Uri "$api/courses" -Headers $admin).Count

# Поиск, фильтры, сортировка (параметры как в фильтрах фронтенда)
Invoke-RestMethod -Uri "$api/courses?category=math&sortBy=credits&sortDir=desc" -Headers $admin |
    Format-Table code, instructor, credits, day, start, end, seatsLeft

# Один курс и варианты фильтров
Invoke-RestMethod -Uri "$api/courses/21" -Headers $admin
Invoke-RestMethod -Uri "$api/courses/meta" -Headers $admin

# Курсы преподавателя (вход под John Smith)
$body = @{ email = "john.smith@kbtu.kz"; password = "teacher123" } | ConvertTo-Json
$john = @{ Authorization = "Bearer $((Invoke-RestMethod -Method Post -Uri "$api/auth/login" -ContentType "application/json" -Body $body).access_token)" }
Invoke-RestMethod -Uri "$api/teacher/courses" -Headers $john | Format-Table code, day, start, end
```

Запись на курсы (Фаза 4) — под студентом:

```powershell
$body = @{ email = "student@kbtu.kz"; password = "student123" } | ConvertTo-Json
$st = @{ Authorization = "Bearer $((Invoke-RestMethod -Method Post -Uri "$api/auth/login" -ContentType "application/json" -Body $body).access_token)" }

# Проверка без записи (dry run) и запись на CS101 (id 1)
Invoke-RestMethod -Method Post -Uri "$api/me/registrations/check" -Headers $st -ContentType "application/json" -Body '{"courseId": 1}'
Invoke-RestMethod -Method Post -Uri "$api/me/registrations" -Headers $st -ContentType "application/json" -Body '{"courseId": 1}'

# Мои курсы и сумма кредитов
$my = Invoke-RestMethod -Uri "$api/me/registrations" -Headers $st
$my.courses | Format-Table code, day, start, end, seatsLeft
$my.totalCredits

# Повторная запись -> 409 err.alreadyRegistered
try { Invoke-RestMethod -Method Post -Uri "$api/me/registrations" -Headers $st -ContentType "application/json" -Body '{"courseId": 1}' }
catch { "$($_.Exception.Response.StatusCode.value__) $($_.ErrorDetails.Message)" }

# Пересечение: STAT201 (id 6, пн 13:00-14:50), затем CS330 (id 15, пн 14:00-15:50) -> 409 err.conflict
Invoke-RestMethod -Method Post -Uri "$api/me/registrations" -Headers $st -ContentType "application/json" -Body '{"courseId": 6}' | Out-Null
try { Invoke-RestMethod -Method Post -Uri "$api/me/registrations" -Headers $st -ContentType "application/json" -Body '{"courseId": 15}' }
catch { "$($_.Exception.Response.StatusCode.value__) $($_.ErrorDetails.Message)" }

# Отмена записи
Invoke-RestMethod -Method Delete -Uri "$api/me/registrations/1" -Headers $st
```

> Тексты на казахском и русском лучше смотреть в Swagger (`/api/docs`) или в PowerShell 7.
> Старый Windows PowerShell 5.1 иногда показывает кириллицу из API «кракозябрами» —
> это особенность отображения в консоли, в базе данных текст хранится правильно.

## API

| Метод и путь | Доступ | Описание |
|---|---|---|
| `POST /api/auth/register` | все | регистрация студента (`name`, `studentId`, `email`, `password`) |
| `POST /api/auth/login` | все | вход (JSON), возвращает JWT на 30 минут |
| `POST /api/auth/token` | все | вход формой — для кнопки Authorize в Swagger |
| `GET /api/auth/me` | любой вошедший | текущий пользователь |
| `POST /api/auth/logout` | любой вошедший | отзыв текущего токена |
| `GET /api/admin/users` | admin | список пользователей; `?role=teacher` — только преподаватели |
| `POST /api/admin/users` | admin | создание аккаунта с любой ролью (например, преподавателя) |
| `GET /api/courses` | любой вошедший | каталог с поиском, фильтрами и сортировкой (см. ниже) |
| `GET /api/courses/meta` | любой вошедший | варианты для фильтров: категории, преподаватели, кредиты, дни |
| `GET /api/courses/{id}` | любой вошедший | один курс |
| `GET /api/teacher/courses` | teacher | курсы, закреплённые за вошедшим преподавателем |
| `POST /api/admin/courses` | admin | создание курса |
| `PUT /api/admin/courses/{id}` | admin | полное изменение курса (все поля и все три языка) |
| `DELETE /api/admin/courses/{id}` | admin | удаление курса (нельзя, если есть записанные студенты) |
| `GET /api/me/registrations` | student | мои курсы, их количество и сумма кредитов |
| `POST /api/me/registrations` | student | запись на курс |
| `POST /api/me/registrations/check` | student | проверка записи без сохранения (dry run) |
| `DELETE /api/me/registrations/{course_id}` | student | отмена своей записи |

Параметры `GET /api/courses` (названия как в фильтрах фронтенда):
`term`, `category`, `day`, `instructor`, `teacherId`, `credits`, `onlyAvailable`,
`sortBy` (`code` / `name` / `instructor` / `credits` / `seats` / `day`),
`sortDir` (`asc` / `desc`), `lang` (`en` / `ru` / `kk` — язык для сортировки по названию).
Значение `all` у `category`, `day`, `instructor` означает «без фильтра».

Курс в ответе имеет ту же форму, что и в исходном `js/api.js`, плюс два поля:

```json
{
  "id": 21, "code": "INFT3107", "category": "cs",
  "name": {"en": "Basics of Information Systems", "ru": "Основы информационных систем", "kk": "Ақпараттық жүйелер негіздері"},
  "description": {"en": "...", "ru": "...", "kk": "..."},
  "instructor": "Issabek A.", "teacherId": 19,
  "credits": 3, "day": "fri", "start": "13:00", "end": "13:50",
  "room": {"kind": "room", "no": "222"},
  "seats": 74, "seatsLeft": 74
}
```

`teacherId` — ссылка на аккаунт преподавателя, `seatsLeft` = `seats` − число записанных студентов
(никогда не меньше 0).

Новые коды ошибок Фазы 3 (переводы для них добавятся во фронтенд в Фазе 8,
до этого `t()` просто покажет код):

| HTTP | `code` | Когда |
|---|---|---|
| 404 | `err.notFound` | курса с таким id нет (ключ уже есть в `i18n.js`) |
| 409 | `err.codeTaken` `{code}` | код курса уже занят |
| 422 | `err.teacherNotFound` `{teacherId}` | преподаватель не найден или аккаунт не с ролью teacher |
| 409 | `err.teacherConflict` `{code}` | преподаватель уже ведёт другой курс в это время |
| 409 | `err.roomConflict` `{code}` | аудитория уже занята в это время |
| 409 | `err.seatsBelowRegistered` `{registered}` | мест меньше, чем уже записано студентов |
| 409 | `err.courseHasRegistrations` `{count}` | нельзя удалить курс с записанными студентами |

## Демо-аккаунты (создаются `python -m app.seed`)

Только для демонстрации на локальном компьютере — это не рабочие учётные данные.

| Роль | Email | Пароль | Что можно |
|---|---|---|---|
| Студент | `student@kbtu.kz` | `student123` | каталог, запись и отмена, мои курсы, история, оценки |
| Преподаватель | `teacher@kbtu.kz` | `teacher123` | каталог; запись на курсы запрещена (403) |
| Преподаватель курса | `john.smith@kbtu.kz` (и ещё 15 `имя.фамилия@kbtu.kz`) | `teacher123` | свои курсы, студенты, оценки, профиль |
| Администратор | `admin@kbtu.kz` | `admin123` | всё в `/api/admin/...` |

Новые студенты регистрируются через `POST /api/auth/register`.
Фронтенда сейчас нет: все запросы можно проверить в Swagger `/api/docs` (кнопка **Authorize**).

## Запись на курсы (Фаза 4)

Все четыре эндпоинта доступны **только студентам** (teacher и admin получают 403 `auth.denied`).
Студент всегда берётся из JWT: в URL и в теле запроса нет id пользователя, поэтому создать,
посмотреть или отменить чужую запись невозможно.

### `POST /api/me/registrations` — записаться

Тело: `{"courseId": 1}` — и больше ничего. День, время, аудитория и преподаватель — это
фиксированное расписание курса; попытка передать `day`, `start`, `instructor`, `section`,
`userId` и т.п. даёт 422 `err.validation`.

Ответ **201**: курс в формате каталога с обновлённым `seatsLeft` и временем записи `registeredAt` (UTC).

Проверки — в том же порядке, что и в исходном `CourseAPI.canRegister`:

| HTTP | `code` | Когда |
|---|---|---|
| 404 | `err.notFound` | курса нет |
| 409 | `err.alreadyRegistered` | студент уже записан на этот курс |
| 409 | `err.noSeats` | свободных мест нет |
| 409 | `err.conflict` `{name, code, courseId}` | пересечение с курсом, на который студент уже записан |

Все эти коды уже есть в `js/i18n.js`. Для `err.conflict` параметр `name` содержит все три языка
(`{"en": "Statistics", "ru": "Статистика", "kk": "Статистика"}`) — фронтенд выберет нужный через `loc()`.

**Пересечение:** два занятия пересекаются, только если в один день одно начинается раньше, чем
кончается другое. Занятия «встык» (одно до 10:00, другое с 10:00) разрешены.
В исходном расписании ровно три пары пересекаются: STAT201 / CS330 (пн),
MATH301 / UX201 (вт), CS250 / ECON101 (пт).

### `POST /api/me/registrations/check` — проверить без записи

Тело то же. Ответ 200 `{"ok": true, "seatsLeft": 20}` или **та же ошибка**, что вернул бы
`POST /api/me/registrations`. Ничего не сохраняет (аналог `canRegister` перед окном подтверждения).

### `GET /api/me/registrations` — мои курсы

```json
{"courses": [ {...курс..., "seatsLeft": 19, "registeredAt": "2026-11-13T08:15:02.123456"} ],
 "count": 1, "totalCredits": 5}
```

Курсы в порядке каталога (по id), как в `myCourses()` фронтенда.

### `DELETE /api/me/registrations/{course_id}` — отменить запись

Ответ **204**. Если студент не был записан, тоже 204 (ничего не меняется — как в исходном
фронтенде). 404 `err.notFound`, если курса не существует. Удаляется только запись самого студента.

### Защита от переполнения курса

Запись выполняется **одним атомарным SQL-оператором** `INSERT … SELECT … WHERE`, который вставляет
строку, только если в момент записи: аккаунт — студент, `число записей < seats`, нет пересечения
с курсами этого студента. SQLite выполняет оператор записи, удерживая блокировку записи базы,
поэтому между «проверить» и «записать» ничего не может измениться: два одновременных запроса
не займут одно последнее место. Повторная запись блокируется ограничением
`UNIQUE (user_id, course_id)`. Перед вставкой выполняется обычная проверка, чтобы вернуть понятную
ошибку; если за это время ситуация изменилась, вставка не происходит и ошибка определяется заново.
Это проверено тестами: 60 параллельных запросов на 10 мест дают ровно 10 записей.

### Изменения администратора

Администратор не может перенести курс на время, когда у уже записанного студента идёт другой
его курс: 409 `err.studentScheduleConflict` `{count}` (count — число таких студентов).
Курс с записанными студентами нельзя удалить (409 `err.courseHasRegistrations`) и нельзя уменьшить
число мест ниже числа записанных (409 `err.seatsBelowRegistered`).

## Схема базы данных

```
users                          courses                                  registrations
─────────────────────          ───────────────────────────────          ─────────────────────
id            PK               id             PK (AUTOINCREMENT)        id         PK
name                           code           UNIQUE                    user_id    FK → users.id   (CASCADE)
student_id    UNIQUE NULL      category                                 course_id  FK → courses.id (RESTRICT)
email         UNIQUE           name_en / name_ru / name_kk              created_at
password_hash                  description_en / _ru / _kk               UNIQUE (user_id, course_id)
role          CHECK            teacher_id     FK → users.id (RESTRICT)
created_at                     credits, day, start_time, end_time
                               room_kind, room_no, seats
login_attempts                 created_at, updated_at
revoked_tokens (user_id FK → users.id CASCADE)
```

- **Преподаватель ↔ курсы**: `courses.teacher_id` → `users.id`, один преподаватель — много курсов.
  Имя преподавателя не хранится в курсе отдельным текстом: `instructor` в ответе API — это имя
  связанного аккаунта. Назначить курс можно только аккаунту с ролью teacher (проверка в сервисе).
  `ON DELETE RESTRICT`: аккаунт преподавателя с курсами удалить нельзя.
- **Тексты на трёх языках** — отдельные обязательные колонки `*_en`, `*_ru`, `*_kk`.
- **`registrations`** — записи студентов на курсы (Фаза 4). `UNIQUE (user_id, course_id)` запрещает
  дубли, `RESTRICT` не даёт удалить курс с записанными студентами, `CASCADE` удаляет записи вместе
  с аккаунтом студента. Свободные места = `seats` − число строк этого курса.
- **AUTOINCREMENT** у курсов: id удалённого курса никогда не выдаётся повторно (фронтенд опирается
  на id — например, фото преподавателя для курса 21).

Ограничения CHECK в таблице `courses` (действуют, даже если обойти API):

| Ограничение | Правило |
|---|---|
| `ck_courses_code_length` | длина кода 5–10 символов |
| `ck_courses_category` | `cs`, `math`, `languages`, `physics`, `economics`, `design` (для них есть переводы во фронтенде) |
| `ck_courses_names_present` / `ck_courses_descriptions_present` | все три языка не пустые |
| `ck_courses_credits` | 1–10 |
| `ck_courses_day` | `mon`–`fri` |
| `ck_courses_time_format` | время в формате `ЧЧ:ММ` |
| `ck_courses_time_order` | начало раньше конца |
| `ck_courses_room_kind` / `ck_courses_room_no` | `room` или `lab`; номер 1–10 символов |
| `ck_courses_seats` | 1–500 |

Правила, которые проверяет сервис (их нельзя выразить простым CHECK): преподаватель не может
вести два курса в пересекающееся время; аудитория не может быть занята двумя курсами одновременно
(курсы «встык», например 09:00–10:50 и 10:50–12:00, допускаются); число мест нельзя сделать
меньше числа записанных студентов.

**Почему поиск выполняется в Python, а не в SQL:** в SQLite функции `LOWER()` и `LIKE` без учёта
регистра работают только для латиницы, поэтому поиск «программ» или «ҚАЗАҚ» в SQL не нашёл бы
курсы. Каталог небольшой, поэтому курсы загружаются одним запросом, а фильтрация и сортировка
(с правильным порядком казахских букв ә, ғ, қ, ң, ө, ұ, ү, һ, і) выполняются в Python.

Коды ошибок совпадают с ключами перевода в `js/i18n.js`:

| HTTP | `code` | Когда |
|---|---|---|
| 401 | `auth.invalid` `{n}` | неверный email или пароль; `n` — оставшиеся попытки |
| 429 | `auth.locked` `{seconds}` | аккаунт временно заблокирован (+ заголовок `Retry-After`) |
| 409 | `auth.emailTaken` / `auth.idTaken` | email или студенческий ID уже заняты |
| 401 | `auth.loginFirst` | нет токена, токен неверный или отозван |
| 401 | `auth.sessionExpired` | срок токена истёк |
| 403 | `auth.denied` | недостаточно прав |
| 422 | `err.validation` `{fields}` | неверные входные данные (значения полей не возвращаются) |

## Безопасность: как это устроено

- **Пароли** — PBKDF2-HMAC-SHA256, 600 000 итераций (рекомендация OWASP), случайная
  16-байтовая соль для каждого пароля, сравнение за постоянное время. Формат:
  `pbkdf2_sha256$600000$<соль>$<хеш>`. Хеши со старым, меньшим числом итераций
  автоматически обновляются при следующем входе.
- **Блокировка** хранится в базе (таблица `login_attempts`), а не в браузере. Счётчик ведётся
  по email, в том числе для несуществующих адресов, а для неизвестного email всё равно
  выполняется полная проверка хеша — по ответу и времени ответа нельзя узнать, зарегистрирован ли email.
  Попытки входа обрабатываются последовательно, поэтому параллельные запросы не могут
  «проскочить» мимо счётчика.
- **RBAC** — роль всегда берётся из базы данных, а не из токена: если администратор изменит роль,
  это действует сразу, даже для уже выданных токенов. Публичная регистрация создаёт только студентов;
  преподавателей и администраторов создаёт администратор.
- **JWT** — HS256, обязательные поля `sub`, `jti`, `iat`, `exp`, `type`; токены с `alg: none`,
  чужой подписью или изменённым содержимым отклоняются.

### Выход и ограничения JWT

JWT — «stateless» токен: сервер проверяет подпись и срок, но сам по себе не может
«забыть» уже выданный токен. Поэтому реализован **отзыв токенов**:

- у каждого токена уникальный `jti`; `POST /api/auth/logout` записывает его в таблицу
  `revoked_tokens`, и все дальнейшие запросы с этим токеном получают 401;
- выход завершает только текущую сессию (другой браузер с другим токеном остаётся в системе);
- записи об отозванных токенах удаляются после истечения их срока — таблица не растёт бесконечно.

Оставшиеся ограничения (приемлемые для учебного проекта):

- если токен украден до выхода, он действует до выхода владельца или максимум 30 минут;
- refresh-токенов нет: через 30 минут нужно войти заново (так же, как в исходном фронтенде);
- последовательная обработка входов работает в рамках одного процесса uvicorn — именно так
  запускается этот проект; для нескольких процессов понадобилась бы блокировка на уровне базы;
- минимальная длина пароля — 6 символов, как в форме регистрации фронтенда; демо-пароли
  простые и предназначены только для демонстрации.

## Структура

```
backend/
├── app/
│   ├── main.py            # создание приложения, CORS, роутеры /api (чистый API)
│   ├── config.py          # настройки из .env, проверка SECRET_KEY
│   ├── database.py        # SQLAlchemy engine, сессии, init_db / close_db
│   ├── models.py          # User, Course, Registration (+term_id), LoginAttempt, RevokedToken,
│   │                      # AcademicTerm, StudentProfile, Grade, StaffProfile
│   ├── roles.py           # Role: student / teacher / admin
│   ├── schemas.py         # проверка входных данных и формат ответов
│   ├── security.py        # PBKDF2 и JWT
│   ├── deps.py            # get_current_user, require_roles(...)
│   ├── errors.py          # единый формат ошибок
│   ├── seed.py            # python -m app.seed
│   ├── seed_data.py       # 21 исходный курс и 16 преподавателей
│   ├── seed_demo_academic.py # python -m app.seed_demo_academic: демо-оценки и профили
│   ├── grading.py         # шкала оценок и GPA (чистые функции)
│   ├── services/
│   │   ├── auth.py        # регистрация, вход с блокировкой, выдача и отзыв токенов
│   │   ├── lockout.py     # правила блокировки (чистые функции)
│   │   ├── catalog.py     # поиск, фильтры, сортировка, пересечение времени (чистые функции)
│   │   ├── search.py      # общий поиск: курсы, преподаватели, студенты (только админ) (финал)
│   │   ├── courses.py     # курсы в базе: места, создание/изменение/удаление, конфликты
│   │   ├── enrollment.py  # правила записи и атомарный SQL записи (чистый модуль)
│   │   ├── registrations.py # запись / отмена / мои курсы / история (база данных)
│   │   ├── academics.py   # семестры, профили студентов, оценки, GPA
│   │   ├── staff.py       # профиль преподавателя (Этап 3)
│   │   └── users.py       # админ: изменение/удаление пользователей, обзор записей (Этап 3)
│   └── routers/
│       ├── health.py      # /api/health
│       ├── auth.py        # /api/auth/...
│       ├── courses.py     # /api/courses...
│       ├── me.py          # /api/me/registrations... (+ /history)
│       ├── academics.py   # /api/me/academic-profile, grades, academic-summary
│       ├── teacher.py     # /api/teacher/courses, students, grades, profile
│       ├── admin.py       # /api/admin/users, courses, terms, profiles, registrations
│       └── search.py      # /api/search (финал)
├── tests/                 # pytest (598 тестов)
├── requirements.txt
├── pytest.ini
└── .env.example
```

## Этап 2: академическая система (профили, семестры, оценки, GPA)

### Запуск

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m app.seed                 # пользователи, 21 курс + текущий семестр (по сегодняшней дате)
python -m app.seed_demo_academic   # ТОЛЬКО для демо-базы: демо-студенты, профили и оценки
uvicorn app.main:app --reload
```

Существующая `kbtu.db` обновляется сама: этап 2 добавляет только **новые** таблицы
(`academic_terms`, `student_profiles`, `grades`), а их создаёт `init_db()` при старте.
Таблицы `users`, `courses`, `registrations` не менялись.

### Демо-данные (`python -m app.seed_demo_academic`)

Не запускается автоматически. Всё созданное помечено: профиль `isDemo: true`,
оценки `source: "demo"`, `isDemo: true`. Кабинет студента показывает плашку
«Демонстрационные данные» и бейдж «демо» у каждой такой оценки. Команду можно
запускать повторно: она ничего не дублирует, а профиль, заданный администратором,
не перезаписывает.

| Аккаунт | Пароль | Профиль | GPA / кредиты |
|---|---|---|---|
| student@kbtu.kz (уже есть) | student123 | ИС, 3 курс, 2024 | 3.54 / 72 |
| a.sadvakassova@kbtu.kz | student123 | ИС, 4 курс, 2023 | 3.90 / 112 |
| m.zhaksybekova@kbtu.kz | student123 | ИС, 3 курс, 2024 (есть F) | 2.66 / 68 |
| a.kim@kbtu.kz | student123 | ПИ, 3 курс, 2024 | 3.20 / 72 |
| d.omarov@kbtu.kz | student123 | ПИ, 2 курс, 2025 | 3.73 / 36 |
| a.tleuov@kbtu.kz | student123 | ПИ, 1 курс, 2026 | — / 0 |

Источник — Demo Accounts прошлой версии фронтенда (`auth.js`, `student.js`).
Курсы демо-учебного плана (CSCI1101 …) не входят в 21 курс каталога, поэтому у демо-оценок
`course.id = null`, а код, название и кредиты хранятся в самой оценке. В каталог они не попадают.

Оценки ставят преподаватели курсов (пароль `teacher123`), например
`john.smith@kbtu.kz` (CS101, CS250) — `POST /api/teacher/grades`.

### Схема базы данных

```
users (без изменений) ──1:1── student_profiles
  │ id                         user_id PK/FK → users.id (CASCADE)
  │ role                       faculty_en/ru/kk, specialty_en/ru/kk, department_en/ru/kk (NULL)
  │                            degree (bachelor|master|doctorate), study_year (1..program_years),
  │                            program_years (1..8), enrollment_year, academic_status
  │                            (active|leave|graduated), required_credits (NULL), is_demo
  │
  ├──< registrations (без изменений) >── courses (без изменений)
  │                                          │ id, code, teacher_id → users.id
  │                                          │
  └──< grades >──────────────────────────────┘ course_id → courses.id (SET NULL, NULL у демо)
         id                                    teacher_id → users.id (SET NULL, NULL у демо)
         student_id → users.id (CASCADE)       term_id → academic_terms.id (RESTRICT)
         letter (A..F), source (teacher|demo)
         course_code, course_name_en/ru/kk, credits  (копия курса на момент оценки)
         UNIQUE (student_id, term_id, course_code)

academic_terms
  id, year, season (spring|summer|fall), is_current
  UNIQUE (year, season); частичный уникальный индекс: не больше одного is_current = 1
```

### Правила

- GPA по шкале 4.0: A 4.00, A- 3.67, B+ 3.33, B 3.00, B- 2.67, C+ 2.33, C 2.00, C- 1.67, D+ 1.33, D 1.00, F 0.00.
  `GPA = Σ(баллы × кредиты) / Σ кредитов`, округление half-up до 0.01. Считается только на сервере (`app/grading.py`).
- F входит в GPA, но кредиты не засчитывает. Без оценок GPA = `null` (не 0).
- Преподаватель ставит оценку только по **своему** курсу, только **записанному** студенту и только в **текущем** семестре; одна оценка на (студент, курс, семестр); изменять можно только оценки текущего семестра.
- Студент видит только свои данные: в `/api/me/...` нет id пользователя.
- Новое правило записи: от курса **с итоговой оценкой** отказаться нельзя (`409 err.gradedCourse`); без оценки отмена работает как раньше.

### API этапа 2

Все эндпоинты требуют JWT; ошибки в обычном формате `{"detail": {"code", "params"}}`.

| Метод и путь | Роль | Ответ / ошибки |
|---|---|---|
| `GET /api/me/academic-profile` | student | профиль; `404 err.profileNotFound`, если не заполнен |
| `GET /api/me/grades` | student | `{grades: [GradeOut], count}` — от старого семестра к новому |
| `GET /api/me/academic-summary` | student | GPA, кредиты, прогресс, GPA по семестрам, текущий семестр |
| `GET /api/teacher/students[?courseId=]` | teacher | `{term, courses: [{course, students: [{student, registeredAt, grade}]}]}`; `403 err.notYourCourse` |
| `POST /api/teacher/grades` | teacher | `{courseId, userId, letter}` → 201; `403 err.notYourCourse`, `404 err.notFound/err.studentNotFound`, `409 err.notRegistered/err.gradeExists {id}/err.noCurrentTerm` |
| `PUT /api/teacher/grades/{id}` | teacher | `{letter}` → 200; `404 err.gradeNotFound`, `403 err.notYourCourse` (чужой курс или демо-оценка), `409 err.termClosed` |
| `GET /api/admin/academic-profiles` | admin | все профили |
| `GET /api/admin/users/{id}/academic-profile` | admin | профиль; `404 err.profileNotFound` |
| `PUT /api/admin/users/{id}/academic-profile` | admin | создать (201) / заменить (200); `404 err.studentNotFound`, `409 err.notStudent` |
| `DELETE /api/admin/users/{id}/academic-profile` | admin | 204 |
| `GET /api/admin/terms`, `POST /api/admin/terms` | admin | `{year, season, isCurrent?}`; `409 err.termExists` |
| `PUT /api/admin/terms/{id}/current` | admin | сделать семестр текущим; `404 err.termNotFound` |

`GradeOut`: `{id, term: {id, year, season, isCurrent}, course: {id|null, code, name: {en,ru,kk}, credits},
letter, points, passed, teacher: {id, name}|null, source, isDemo, gradedAt}`.

`AcademicSummaryOut`: `{gpa, gradedCredits, earnedCredits, requiredCredits, progressPercent,
completedCourses, failedCourses, currentTerm, currentTermGpa, inProgressCourses, inProgressCredits,
terms: [{term, gpa, gradedCredits, earnedCredits, courses}], hasDemoData}`.

Пример профиля для `PUT /api/admin/users/{id}/academic-profile` (удобно через Swagger `/api/docs`):

```json
{"faculty": {"en": "School of IT and Engineering", "ru": "Школа ИТиИ", "kk": "АТИМ"},
 "specialty": {"en": "Information Systems", "ru": "Информационные системы", "kk": "Ақпараттық жүйелер"},
 "department": {"en": "Department of IS", "ru": "Кафедра ИС", "kk": "АЖ кафедрасы"},
 "degree": "bachelor", "studyYear": 2, "programYears": 4, "enrollmentYear": 2025,
 "academicStatus": "active", "requiredCredits": 240}
```

### Тесты этапа 2

- `tests/test_grading.py` — шкала, расчёт и округление GPA, F, семестры (работает и без FastAPI);
  сверка демо-GPA с независимой формулой старого `frontend-e2e.js`.
- `tests/test_academic_api.py` — профили, семестры, оценки, GPA, RBAC, чужие оценки,
  принадлежность курса, закрытые семестры, демо-сид, регрессия записи на курсы.
- (Браузерный тест `e2e/test_student_dashboard_e2e.py` удалён в Этапе 3 вместе со старым фронтендом.)

### Известные ограничения этапа 2

- Решено в Этапе 3: записи привязаны к семестру, профиль преподавателя хранится в базе,
  админ может менять и удалять пользователей (см. раздел «Этап 3»).


## Этап 3: чистый API, записи по семестрам, профиль преподавателя, админка

### Что изменилось

- **Фронтенд удалён** (папка `online-class-schedule/`, браузерные тесты `e2e/`, контрактный тест).
  Сервер — только API. `GET /` отвечает `{name, version, docs, health}`.
  CORS по умолчанию разрешает `localhost` и `127.0.0.1` на портах 5173, 3000, 5500;
  другие адреса — в `CORS_ORIGINS` в `.env`.
- **Записи по семестрам.** У `registrations` новый столбец `term_id` (FK на `academic_terms`,
  ON DELETE RESTRICT) и UNIQUE (`user_id`, `course_id`, `term_id`). Места, пересечения времени,
  «Мои курсы», список студентов преподавателя и выставление оценок учитывают **только текущий
  семестр**. Первая запись создаёт текущий семестр по сегодняшней дате, если его ещё нет.
  Когда админ делает текущим другой семестр, старые записи уходят в историю:
  `GET /api/me/registrations/history`. Тот же курс можно взять снова в новом семестре.
  Атомарный SQL записи (`ENROLL_SQL`) получил параметр `:term_id`.
- **Обновление старой базы.** `init_db()` один раз перестраивает таблицу `registrations`
  базы Этапа 1/2 и кладёт все старые записи в текущий семестр (`_upgrade_registrations_to_terms`).
  Удалять `kbtu.db` не нужно.
- **Профиль преподавателя** (`staff_profiles`, 1:1 с `users`): факультет, кафедра, должность на трёх
  языках, кабинет. Админ: `GET/PUT/DELETE /api/admin/users/{id}/staff-profile`,
  `GET /api/admin/staff-profiles`; преподаватель: `GET /api/teacher/profile`.
  `python -m app.seed_demo_academic` создаёт демо-профили (`isDemo: true`) для 16 преподавателей.
- **Админка:** `GET/PUT/DELETE /api/admin/users/{id}`, `GET /api/admin/registrations`
  (по умолчанию текущий семестр; фильтры `termId`, `courseId`, `userId`).
  Защита данных: нельзя удалить себя или снять с себя роль admin; преподаватель с курсами
  или выставленными оценками не удаляется; студент с оценками не удаляется и не меняет роль;
  студент с записями не меняет роль.

### Известные ограничения Этапа 3

- Удалить курс, у которого есть записи хотя бы в одном семестре (в том числе в истории), нельзя:
  записи — это история студентов. Курс можно изменить.
- Оценка привязана к семестру, а запись — тоже; отказаться от курса с оценкой нельзя
  (`409 err.gradedCourse`), как и в Этапе 2.
