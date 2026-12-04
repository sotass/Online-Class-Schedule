/* =================================
   ADMIN PANEL (role "admin" only)

   Everything goes through the backend API:
     GET/POST       /api/admin/users          PUT/DELETE /api/admin/users/{id}
     POST           /api/admin/courses        PUT/DELETE /api/admin/courses/{id}
     GET            /api/admin/registrations  (current term)

   The server checks the role (403 for everyone else) and all the rules
   (an admin cannot delete themselves, a course with students cannot be
   deleted, no room or teacher double booking, ...). The page only shows
   the translated error the server returns.
   ================================= */

Object.assign(TRANSLATIONS.en, {
    "nav.admin": "Admin panel",
    "adm.title": "Admin panel",
    "adm.subtitle": "Manage users and courses, see all registrations of the current term",
    "adm.tab.users": "Users",
    "adm.tab.courses": "Courses",
    "adm.tab.registrations": "Registrations",
    "adm.newUser": "New user",
    "adm.editUser": "Edit user",
    "adm.newCourse": "New course",
    "adm.editCourse": "Edit course",
    "adm.save": "Save",
    "adm.cancel": "Cancel",
    "adm.edit": "Edit",
    "adm.delete": "Delete",
    "adm.saved": "Saved.",
    "adm.deleted": "Deleted.",
    "adm.confirmDelete": "Delete \"{name}\"? This cannot be undone.",
    "adm.col.name": "Name",
    "adm.col.email": "Email",
    "adm.col.role": "Role",
    "adm.col.studentId": "Student ID",
    "adm.col.actions": "Actions",
    "adm.col.code": "Code",
    "adm.col.course": "Course",
    "adm.col.teacher": "Teacher",
    "adm.col.schedule": "Schedule",
    "adm.col.seats": "Seats (free / all)",
    "adm.col.student": "Student",
    "adm.col.registeredAt": "Registered",
    "adm.password": "Password",
    "adm.passwordKeep": "Password (empty = keep the old one)",
    "adm.studentIdHint": "Student ID (students only)",
    "adm.nameIn": "Name ({lang})",
    "adm.descriptionIn": "Description ({lang})",
    "adm.category": "Category",
    "adm.credits": "Credits",
    "adm.day": "Day",
    "adm.start": "Start",
    "adm.end": "End",
    "adm.roomKind": "Room type",
    "adm.roomNo": "Room number",
    "adm.seats": "Seats",
    "adm.term": "Term: {term}",
    "adm.noTerm": "No current term",
    "adm.count": "Total: {n}",
    "adm.empty": "Nothing here yet.",
    "err.userNotFound": "Account not found.",
    "err.notTeacher": "Staff profiles are for teacher accounts only.",
    "err.selfRoleChange": "You cannot remove your own admin role.",
    "err.cannotDeleteSelf": "You cannot delete your own account.",
    "err.teacherHasCourses": "This teacher has {count} course(s). Give the courses to another teacher first.",
    "err.teacherHasGrades": "This teacher gave {count} grade(s), so the account is kept.",
    "err.userHasGrades": "This student has {count} official grade(s), so the account is kept.",
    "err.userHasRegistrations": "This student is enrolled in {count} course(s). Cancel the registrations first.",
    "field.code": "Code",
    "field.teacherId": "Teacher",
    "field.seats": "Seats",
    "field.credits": "Credits",
    "field.role": "Role",
    "field.start": "Start",
    "field.end": "End",
    "field.room": "Room",
    "field.day": "Day",
    "field.category": "Category"
});

Object.assign(TRANSLATIONS.ru, {
    "nav.admin": "Админ-панель",
    "adm.title": "Админ-панель",
    "adm.subtitle": "Управление пользователями и курсами, все записи текущего семестра",
    "adm.tab.users": "Пользователи",
    "adm.tab.courses": "Курсы",
    "adm.tab.registrations": "Записи",
    "adm.newUser": "Новый пользователь",
    "adm.editUser": "Изменить пользователя",
    "adm.newCourse": "Новый курс",
    "adm.editCourse": "Изменить курс",
    "adm.save": "Сохранить",
    "adm.cancel": "Отмена",
    "adm.edit": "Изменить",
    "adm.delete": "Удалить",
    "adm.saved": "Сохранено.",
    "adm.deleted": "Удалено.",
    "adm.confirmDelete": "Удалить «{name}»? Это нельзя отменить.",
    "adm.col.name": "Имя",
    "adm.col.email": "Email",
    "adm.col.role": "Роль",
    "adm.col.studentId": "ID студента",
    "adm.col.actions": "Действия",
    "adm.col.code": "Код",
    "adm.col.course": "Курс",
    "adm.col.teacher": "Преподаватель",
    "adm.col.schedule": "Расписание",
    "adm.col.seats": "Места (свободно / всего)",
    "adm.col.student": "Студент",
    "adm.col.registeredAt": "Дата записи",
    "adm.password": "Пароль",
    "adm.passwordKeep": "Пароль (пусто = оставить старый)",
    "adm.studentIdHint": "ID студента (только для студентов)",
    "adm.nameIn": "Название ({lang})",
    "adm.descriptionIn": "Описание ({lang})",
    "adm.category": "Категория",
    "adm.credits": "Кредиты",
    "adm.day": "День",
    "adm.start": "Начало",
    "adm.end": "Конец",
    "adm.roomKind": "Тип аудитории",
    "adm.roomNo": "Номер аудитории",
    "adm.seats": "Мест",
    "adm.term": "Семестр: {term}",
    "adm.noTerm": "Нет текущего семестра",
    "adm.count": "Всего: {n}",
    "adm.empty": "Пока пусто.",
    "err.userNotFound": "Аккаунт не найден.",
    "err.notTeacher": "Профиль сотрудника можно создать только для преподавателя.",
    "err.selfRoleChange": "Нельзя убрать у себя роль администратора.",
    "err.cannotDeleteSelf": "Нельзя удалить свой собственный аккаунт.",
    "err.teacherHasCourses": "У преподавателя курсов: {count}. Сначала передайте их другому преподавателю.",
    "err.teacherHasGrades": "Преподаватель поставил оценок: {count}, поэтому аккаунт сохраняется.",
    "err.userHasGrades": "У студента есть официальные оценки ({count}), поэтому аккаунт сохраняется.",
    "err.userHasRegistrations": "Студент записан на курсы ({count}). Сначала отмените записи.",
    "field.code": "Код",
    "field.teacherId": "Преподаватель",
    "field.seats": "Места",
    "field.credits": "Кредиты",
    "field.role": "Роль",
    "field.start": "Начало",
    "field.end": "Конец",
    "field.room": "Аудитория",
    "field.day": "День",
    "field.category": "Категория"
});

Object.assign(TRANSLATIONS.kk, {
    "nav.admin": "Әкімші панелі",
    "adm.title": "Әкімші панелі",
    "adm.subtitle": "Пайдаланушылар мен курстарды басқару, ағымдағы семестрдің барлық тіркелулері",
    "adm.tab.users": "Пайдаланушылар",
    "adm.tab.courses": "Курстар",
    "adm.tab.registrations": "Тіркелулер",
    "adm.newUser": "Жаңа пайдаланушы",
    "adm.editUser": "Пайдаланушыны өзгерту",
    "adm.newCourse": "Жаңа курс",
    "adm.editCourse": "Курсты өзгерту",
    "adm.save": "Сақтау",
    "adm.cancel": "Болдырмау",
    "adm.edit": "Өзгерту",
    "adm.delete": "Жою",
    "adm.saved": "Сақталды.",
    "adm.deleted": "Жойылды.",
    "adm.confirmDelete": "«{name}» жою керек пе? Мұны қайтару мүмкін емес.",
    "adm.col.name": "Аты",
    "adm.col.email": "Email",
    "adm.col.role": "Рөлі",
    "adm.col.studentId": "Студент ID",
    "adm.col.actions": "Әрекеттер",
    "adm.col.code": "Коды",
    "adm.col.course": "Курс",
    "adm.col.teacher": "Оқытушы",
    "adm.col.schedule": "Кесте",
    "adm.col.seats": "Орындар (бос / барлығы)",
    "adm.col.student": "Студент",
    "adm.col.registeredAt": "Тіркелген күні",
    "adm.password": "Құпиясөз",
    "adm.passwordKeep": "Құпиясөз (бос = ескісін қалдыру)",
    "adm.studentIdHint": "Студент ID (тек студенттерге)",
    "adm.nameIn": "Атауы ({lang})",
    "adm.descriptionIn": "Сипаттамасы ({lang})",
    "adm.category": "Санат",
    "adm.credits": "Кредиттер",
    "adm.day": "Күн",
    "adm.start": "Басталуы",
    "adm.end": "Аяқталуы",
    "adm.roomKind": "Аудитория түрі",
    "adm.roomNo": "Аудитория нөмірі",
    "adm.seats": "Орын саны",
    "adm.term": "Семестр: {term}",
    "adm.noTerm": "Ағымдағы семестр жоқ",
    "adm.count": "Барлығы: {n}",
    "adm.empty": "Әзірге бос.",
    "err.userNotFound": "Аккаунт табылмады.",
    "err.notTeacher": "Қызметкер профилі тек оқытушыға арналған.",
    "err.selfRoleChange": "Өз әкімші рөліңізді алып тастай алмайсыз.",
    "err.cannotDeleteSelf": "Өз аккаунтыңызды жоя алмайсыз.",
    "err.teacherHasCourses": "Оқытушының курстары бар: {count}. Алдымен оларды басқа оқытушыға беріңіз.",
    "err.teacherHasGrades": "Оқытушы {count} баға қойған, сондықтан аккаунт сақталады.",
    "err.userHasGrades": "Студенттің ресми бағалары бар ({count}), сондықтан аккаунт сақталады.",
    "err.userHasRegistrations": "Студент курстарға тіркелген ({count}). Алдымен тіркелулерді болдырмаңыз.",
    "field.code": "Коды",
    "field.teacherId": "Оқытушы",
    "field.seats": "Орындар",
    "field.credits": "Кредиттер",
    "field.role": "Рөлі",
    "field.start": "Басталуы",
    "field.end": "Аяқталуы",
    "field.room": "Аудитория",
    "field.day": "Күн",
    "field.category": "Санат"
});

const ADMIN_CATEGORIES = ["cs", "math", "languages", "physics", "economics", "design"];
const ADMIN_ROLES = ["student", "teacher", "admin"];
const ADMIN_LANGS = ["en", "ru", "kk"];

const adminState = {
    tab: "users",
    users: [],
    registrations: [],
    editUserId: null,      // null = the form creates a new user
    editCourseId: null     // null = the form creates a new course
};

// =================================
// DATA
// =================================
const AdminAPI = {

    async load() {
        const [users, registrations] = await Promise.all([
            ApiClient.get("/admin/users"),
            ApiClient.get("/admin/registrations")
        ]);

        adminState.users = users;
        adminState.registrations = registrations;
    },

    teachers() {
        return adminState.users.filter(user => user.role === "teacher");
    }
};

// Runs a change on the server, then reloads the data and redraws the panel.
async function adminRun(request, doneMessage) {
    try {
        await request();
    } catch (error) {
        alert(errorMessage(error));
        return false;
    }

    try {
        await Promise.all([AdminAPI.load(), CourseAPI.load()]);
    } catch (error) {
        alert(errorMessage(error));
    }

    if (doneMessage) alert(doneMessage);

    if (currentView === "admin") showAdminPanel();
    return true;
}

function adminTab(tab) {
    adminState.tab = tab;
    showAdminPanel();
}

// =================================
// PAGE
// =================================
function showAdminPanel() {

    if (!currentUser || currentUser.role !== "admin") {
        navigate("dashboard");
        return;
    }

    const tabs = ["users", "courses", "registrations"];

    let body = "";
    if (adminState.tab === "users") body = adminUsersTab();
    if (adminState.tab === "courses") body = adminCoursesTab();
    if (adminState.tab === "registrations") body = adminRegistrationsTab();

    app.innerHTML = `
        ${header()}

        <main class="container admin-view">

            <h1 class="page-title">${t("adm.title")}</h1>
            <p class="subtitle">${t("adm.subtitle")}</p>

            <div class="admin-tabs" role="tablist">
                ${tabs.map(tab => `
                    <button type="button" role="tab"
                        class="btn ${adminState.tab === tab ? "" : "btn-light"}"
                        aria-selected="${adminState.tab === tab}"
                        onclick="adminTab('${tab}')">
                        ${t("adm.tab." + tab)}
                    </button>
                `).join("")}
            </div>

            ${body}

        </main>

        <footer class="footer">
            ${t("footer")}
        </footer>
    `;

    if (adminState.tab === "users") bindUserForm();
    if (adminState.tab === "courses") bindCourseForm();
}

// ---------- users ----------

function adminUsersTab() {
    const editing = adminState.users.find(user => user.id === adminState.editUserId) || null;
    const u = editing || { name: "", email: "", role: "student", studentId: "" };

    return `
        <div class="card">
            <h3>${editing ? t("adm.editUser") : t("adm.newUser")}</h3>

            <form id="adminUserForm" class="filters-grid admin-form">
                <div>
                    <label for="admUserName">${t("adm.col.name")}</label>
                    <input id="admUserName" name="name" required value="${esc(u.name)}">
                </div>
                <div>
                    <label for="admUserEmail">${t("adm.col.email")}</label>
                    <input id="admUserEmail" name="email" type="email" required value="${esc(u.email)}">
                </div>
                <div>
                    <label for="admUserRole">${t("adm.col.role")}</label>
                    <select id="admUserRole" name="role">
                        ${optionList(ADMIN_ROLES.map(role => [role, t("role." + role)]), u.role)}
                    </select>
                </div>
                <div>
                    <label for="admUserSid">${t("adm.studentIdHint")}</label>
                    <input id="admUserSid" name="studentId" value="${esc(u.studentId || "")}">
                </div>
                <div>
                    <label for="admUserPassword">${editing ? t("adm.passwordKeep") : t("adm.password")}</label>
                    <input id="admUserPassword" name="password" type="password"
                        autocomplete="new-password" ${editing ? "" : "required"}>
                </div>
                <div class="filter-wide filter-actions">
                    <button class="btn" type="submit">${t("adm.save")}</button>
                    ${editing ? `<button class="btn btn-light" type="button" onclick="adminCancelUser()">${t("adm.cancel")}</button>` : ""}
                </div>
            </form>
        </div>

        <div class="card">
            <p class="muted">${t("adm.count", { n: adminState.users.length })}</p>
            <div class="sd-table-wrap">
                <table class="sd-table">
                    <thead><tr>
                        <th>${t("adm.col.name")}</th>
                        <th>${t("adm.col.email")}</th>
                        <th>${t("adm.col.role")}</th>
                        <th>${t("adm.col.studentId")}</th>
                        <th>${t("adm.col.actions")}</th>
                    </tr></thead>
                    <tbody>
                        ${adminState.users.map(user => `
                            <tr>
                                <td>${esc(user.name)}</td>
                                <td>${esc(user.email)}</td>
                                <td>${esc(t("role." + user.role))}</td>
                                <td>${user.studentId ? esc(user.studentId) : "—"}</td>
                                <td class="admin-actions">
                                    <button class="btn btn-light" type="button" onclick="adminEditUser(${user.id})">${t("adm.edit")}</button>
                                    <button class="btn btn-light" type="button" onclick="adminDeleteUser(${user.id})">${t("adm.delete")}</button>
                                </td>
                            </tr>
                        `).join("")}
                    </tbody>
                </table>
            </div>
        </div>
    `;
}

function bindUserForm() {
    document.getElementById("adminUserForm").onsubmit = function(e) {
        e.preventDefault();

        const form = new FormData(this);
        const studentId = form.get("studentId").trim();
        const password = form.get("password");

        const body = {
            name: form.get("name").trim(),
            email: form.get("email").trim(),
            role: form.get("role"),
            studentId: studentId || null
        };

        if (password) body.password = password;

        const id = adminState.editUserId;

        adminRun(
            () => id === null
                ? ApiClient.post("/admin/users", body)
                : ApiClient.put("/admin/users/" + id, body),
            t("adm.saved")
        ).then(ok => {
            if (ok) {
                adminState.editUserId = null;
                showAdminPanel();
            }
        });
    };
}

function adminEditUser(id) {
    adminState.editUserId = id;
    showAdminPanel();
    window.scrollTo(0, 0);
}

function adminCancelUser() {
    adminState.editUserId = null;
    showAdminPanel();
}

function adminDeleteUser(id) {
    const user = adminState.users.find(item => item.id === id);

    if (!user || !confirm(t("adm.confirmDelete", { name: user.name }))) return;

    adminRun(() => ApiClient.delete("/admin/users/" + id), t("adm.deleted"));
}

// ---------- courses ----------

function adminCoursesTab() {
    const courses = CourseAPI.search({ sortBy: "code" });
    const editing = CourseAPI.getById(adminState.editCourseId);
    const teachers = AdminAPI.teachers();

    const c = editing || {
        code: "", category: "cs",
        name: { en: "", ru: "", kk: "" },
        description: { en: "", ru: "", kk: "" },
        teacherId: teachers.length ? teachers[0].id : "",
        credits: 5, day: "mon", start: "09:00", end: "10:50",
        room: { kind: "room", no: "" }, seats: 30
    };

    return `
        <div class="card">
            <h3>${editing ? t("adm.editCourse") : t("adm.newCourse")}</h3>

            <form id="adminCourseForm" class="filters-grid admin-form">
                <div>
                    <label for="admCode">${t("adm.col.code")}</label>
                    <input id="admCode" name="code" required value="${esc(c.code)}">
                </div>
                <div>
                    <label for="admCategory">${t("adm.category")}</label>
                    <select id="admCategory" name="category">
                        ${optionList(ADMIN_CATEGORIES.map(cat => [cat, t("cat." + cat)]), c.category)}
                    </select>
                </div>
                <div>
                    <label for="admTeacher">${t("adm.col.teacher")}</label>
                    <select id="admTeacher" name="teacherId">
                        ${optionList(teachers.map(teacher => [teacher.id, teacher.name]), c.teacherId)}
                    </select>
                </div>
                <div>
                    <label for="admCredits">${t("adm.credits")}</label>
                    <input id="admCredits" name="credits" type="number" min="1" max="10" required value="${c.credits}">
                </div>

                ${ADMIN_LANGS.map(lang => `
                    <div>
                        <label for="admName_${lang}">${t("adm.nameIn", { lang: lang.toUpperCase() })}</label>
                        <input id="admName_${lang}" name="name_${lang}" required value="${esc(c.name[lang])}">
                    </div>
                `).join("")}

                ${ADMIN_LANGS.map(lang => `
                    <div>
                        <label for="admDesc_${lang}">${t("adm.descriptionIn", { lang: lang.toUpperCase() })}</label>
                        <input id="admDesc_${lang}" name="description_${lang}" required value="${esc(c.description[lang])}">
                    </div>
                `).join("")}

                <div>
                    <label for="admDay">${t("adm.day")}</label>
                    <select id="admDay" name="day">
                        ${optionList(DAY_ORDER.map(day => [day, t("day." + day)]), c.day)}
                    </select>
                </div>
                <div>
                    <label for="admStart">${t("adm.start")}</label>
                    <input id="admStart" name="start" type="time" required value="${c.start}">
                </div>
                <div>
                    <label for="admEnd">${t("adm.end")}</label>
                    <input id="admEnd" name="end" type="time" required value="${c.end}">
                </div>
                <div>
                    <label for="admRoomKind">${t("adm.roomKind")}</label>
                    <select id="admRoomKind" name="roomKind">
                        ${optionList(["room", "lab"].map(kind => [kind, t("room." + kind)]), c.room.kind)}
                    </select>
                </div>
                <div>
                    <label for="admRoomNo">${t("adm.roomNo")}</label>
                    <input id="admRoomNo" name="roomNo" required value="${esc(c.room.no)}">
                </div>
                <div>
                    <label for="admSeats">${t("adm.seats")}</label>
                    <input id="admSeats" name="seats" type="number" min="1" max="500" required value="${c.seats}">
                </div>

                <div class="filter-wide filter-actions">
                    <button class="btn" type="submit">${t("adm.save")}</button>
                    ${editing ? `<button class="btn btn-light" type="button" onclick="adminCancelCourse()">${t("adm.cancel")}</button>` : ""}
                </div>
            </form>
        </div>

        <div class="card">
            <p class="muted">${t("adm.count", { n: courses.length })}</p>
            <div class="sd-table-wrap">
                <table class="sd-table">
                    <thead><tr>
                        <th>${t("adm.col.code")}</th>
                        <th>${t("adm.col.course")}</th>
                        <th>${t("adm.col.teacher")}</th>
                        <th>${t("adm.col.schedule")}</th>
                        <th>${t("adm.col.seats")}</th>
                        <th>${t("adm.col.actions")}</th>
                    </tr></thead>
                    <tbody>
                        ${courses.map(course => `
                            <tr>
                                <td>${esc(course.code)}</td>
                                <td>${esc(loc(course.name))}</td>
                                <td>${esc(course.instructor)}</td>
                                <td>${t("day." + course.day)} ${course.start}–${course.end}, ${esc(roomLabel(course))}</td>
                                <td>${course.seatsLeft} / ${course.seats}</td>
                                <td class="admin-actions">
                                    <button class="btn btn-light" type="button" onclick="adminEditCourse(${course.id})">${t("adm.edit")}</button>
                                    <button class="btn btn-light" type="button" onclick="adminDeleteCourse(${course.id})">${t("adm.delete")}</button>
                                </td>
                            </tr>
                        `).join("")}
                    </tbody>
                </table>
            </div>
        </div>
    `;
}

function bindCourseForm() {
    document.getElementById("adminCourseForm").onsubmit = function(e) {
        e.preventDefault();

        const form = new FormData(this);
        const texts = prefix => ({
            en: form.get(prefix + "_en").trim(),
            ru: form.get(prefix + "_ru").trim(),
            kk: form.get(prefix + "_kk").trim()
        });

        // CourseIn: every field is required (PUT replaces the whole course)
        const body = {
            code: form.get("code").trim(),
            category: form.get("category"),
            name: texts("name"),
            description: texts("description"),
            teacherId: Number(form.get("teacherId")),
            credits: Number(form.get("credits")),
            day: form.get("day"),
            start: form.get("start"),
            end: form.get("end"),
            room: { kind: form.get("roomKind"), no: form.get("roomNo").trim() },
            seats: Number(form.get("seats"))
        };

        const id = adminState.editCourseId;

        adminRun(
            () => id === null
                ? ApiClient.post("/admin/courses", body)
                : ApiClient.put("/admin/courses/" + id, body),
            t("adm.saved")
        ).then(ok => {
            if (ok) {
                adminState.editCourseId = null;
                showAdminPanel();
            }
        });
    };
}

function adminEditCourse(id) {
    adminState.editCourseId = id;
    showAdminPanel();
    window.scrollTo(0, 0);
}

function adminCancelCourse() {
    adminState.editCourseId = null;
    showAdminPanel();
}

function adminDeleteCourse(id) {
    const course = CourseAPI.getById(id);

    if (!course || !confirm(t("adm.confirmDelete", { name: course.code }))) return;

    adminRun(() => ApiClient.delete("/admin/courses/" + id), t("adm.deleted"));
}

// ---------- registrations ----------

function adminRegistrationsTab() {
    const rows = adminState.registrations;
    const term = rows.length ? rows[0].term : CourseAPI.currentTerm();

    return `
        <div class="card">
            <p class="muted">
                ${term ? t("adm.term", { term: t("sd.term." + term.season) + " " + term.year }) : ""}
                ${t("adm.count", { n: rows.length })}
            </p>

            ${rows.length ? `
                <div class="sd-table-wrap">
                    <table class="sd-table">
                        <thead><tr>
                            <th>${t("adm.col.student")}</th>
                            <th>${t("adm.col.studentId")}</th>
                            <th>${t("adm.col.code")}</th>
                            <th>${t("adm.col.course")}</th>
                            <th>${t("adm.col.registeredAt")}</th>
                        </tr></thead>
                        <tbody>
                            ${rows.map(row => `
                                <tr>
                                    <td>${esc(row.student.name)}</td>
                                    <td>${row.student.studentId ? esc(row.student.studentId) : "—"}</td>
                                    <td>${esc(row.course.code)}</td>
                                    <td>${esc(loc(row.course.name))}</td>
                                    <td>${esc(new Date(row.registeredAt + "Z").toLocaleString(currentLang))}</td>
                                </tr>
                            `).join("")}
                        </tbody>
                    </table>
                </div>
            ` : `<p>${t("adm.empty")}</p>`}
        </div>
    `;
}
