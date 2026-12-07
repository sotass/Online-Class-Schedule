const app = document.getElementById("app");
const THEME_KEY = "kbtu-theme";
document.documentElement.dataset.theme = localStorage.getItem(THEME_KEY) === "dark" ? "dark" : "light";

function themeLabel() {
    const dark = document.documentElement.dataset.theme === "dark";
    return {
        en: dark ? "Light mode" : "Dark mode",
        kk: dark ? "Ашық режим" : "Қараңғы режим",
        ru: dark ? "Светлый режим" : "Тёмный режим"
    }[currentLang];
}

function themeButton() {
    return `<button class="theme-toggle" type="button" onclick="toggleTheme(this)">${themeLabel()}</button>`;
}

function toggleTheme(button) {
    const root = document.documentElement;
    root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
    localStorage.setItem(THEME_KEY, root.dataset.theme);
    button.textContent = themeLabel();
}

let currentUser = getLocalCurrentUser();

// login | register | dashboard | courses | mycourses | details
let currentView = "login";

let selectedCourseId = null;

const defaultFilters = {
    term: "",
    category: "all",
    day: "all",
    instructor: "all",
    credits: "all",
    onlyAvailable: false,
    sortBy: "code",
    sortDir: "asc"
};

let filters = { ...defaultFilters };


function userEmail() {
    return currentUser.email.toLowerCase();
}

function myCourses() {
    const ids = CourseAPI.getRegisteredIds(userEmail());

    return CourseAPI.getAll().filter(c => ids.includes(c.id)).map(c => ({
        ...c, ...CourseAPI.getSection(userEmail(), c.id)
    }));
}

function timeRange(c) {
    return c.start + " - " + c.end;
}

function roomLabel(c) {
    return t("room." + c.room.kind) + " " + c.room.no;
}

function optionList(items, selected) {
    return items.map(item => `
        <option value="${esc(item[0])}"
            ${String(item[0]) === String(selected) ? "selected" : ""}>
            ${esc(item[1])}
        </option>
    `).join("");
}

// Shows a translated error returned by CourseAPI (message comes from errorMessage())
function showApiError(result) {
    alert(result.message || t("err.unknown"));
}

// The server said the token is missing, expired or revoked (401):
// go back to the login page.
ApiClient.onUnauthorized = function(error) {
    const wasLoggedIn = currentUser !== null;

    currentUser = null;
    logoutUser();

    if (wasLoggedIn) {
        alert(errorMessage(error));
    }

    showLogin();
};

/* til ayustyrushy */

function langSwitcher(extraClass) {
    return `
        <select
            class="lang-select ${extraClass || ""}"
            aria-label="${t("header.language")}"
            onchange="changeLanguage(this.value)">

            ${Object.keys(LANGS).map(code => `
                <option value="${code}"
                    ${code === currentLang ? "selected" : ""}>
                    ${LANGS[code]}
                </option>
            `).join("")}

        </select>
    `;
}

function changeLanguage(lang) {
    setLanguage(lang);
    render();
}

// Re-draws the page the user is currently on
function render() {

    document.title = t("app.title");

    if (currentView === "register") {
        showRegister();
        return;
    }

    if (!currentUser || currentView === "login") {
        showLogin();
        return;
    }

    navigate(currentView);
}

/* login page */

function showLogin() {
    document.documentElement.dataset.theme = "light";

    currentView = "login";

    document.title = t("app.title");

    app.innerHTML = `
        <div class="login-page">

            <div class="auth-tools">${langSwitcher()}</div>

            <form class="login-form" id="loginForm">

                <h2>${t("login.title")}</h2>

                <div class="login-field">
                    <label for="loginEmail">${t("login.email")}</label>

                    <input
                        id="loginEmail"
                        type="email"
                        name="email"
                        required
                    >
                </div>

                <div class="login-field">
                    <label for="loginPassword">${t("login.password")}</label>

                    <input
                        id="loginPassword"
                        type="password"
                        name="password"
                        required
                    >
                </div>

                <button class="login-button" type="submit">
                    ${t("login.button")}
                </button>

                <p class="login-switch">
                    ${t("login.newStudent")}
                    <a onclick="showRegister()">${t("login.register")}</a>
                </p>

            </form>

            <a href="#cube-panel" class="login-scroll"
                aria-label="${{ kk: 'Төменге өту', ru: 'Перейти ниже', en: 'Scroll down' }[currentLang]}">
                <span aria-hidden="true">↓</span>
            </a>
        </div>

        <section id="cube-panel" class="cube-panel" aria-labelledby="cube-title">
            <div class="cube-caption">
                <h2 id="cube-title">${{
                    kk: "Интерактивті толқын",
                    ru: "Интерактивная волна",
                    en: "Interactive wave"
                }[currentLang]}</h2>

                <p>${{
                    kk: "Толқын жасау үшін курсорды немесе саусағыңызды бетімен жүргізіңіз.",
                    ru: "Проведите курсором или пальцем по поверхности.",
                    en: "Move your pointer or drag across the surface."
                }[currentLang]}</p>
            </div>

            <canvas class="cube-canvas" aria-hidden="true"></canvas>
        </section>
    `;

    document.getElementById("loginForm").onsubmit = async function(e) {

        e.preventDefault();

        const formData = new FormData(this);
        const button = this.querySelector("button[type=submit]");

        const email = formData.get("email").trim();
        const password = formData.get("password");

        button.disabled = true;

        // POST /api/auth/login: the server checks the password and the lockout
        const result = await loginUser(email, password);

        button.disabled = false;

        if (!result.success) {
            alert(result.message);
            return;
        }

        currentUser = result.user;

        navigate("dashboard");
    };

    mountCubeWave(document.querySelector(".cube-canvas"));
    
}

/* registration pagee */

function showRegister() {
    document.documentElement.dataset.theme = localStorage.getItem(THEME_KEY) === "dark" ? "dark" : "light";

    currentView = "register";

    document.title = t("app.title");

    app.innerHTML = `
        <div class="register-page">

            <div class="auth-tools">${themeButton()}${langSwitcher()}</div>

            <div class="register-box">

                <h2>${t("reg.title")}</h2>

                <form id="registerForm">

                    <label>${t("reg.fullName")}</label>
                    <input
                        name="name"
                        type="text"
                        placeholder="${t("reg.namePh")}"
                        required
                    >

                    <label>${t("reg.studentId")}</label>
                    <input
                        name="studentId"
                        type="text"
                        placeholder="24B031234"
                        required
                    >

                    <label>${t("login.email")}</label>
                    <input
                        name="email"
                        type="email"
                        placeholder="student@kbtu.kz"
                        required
                    >

                    <label>${t("login.password")}</label>
                    <input
                        name="password"
                        type="password"
                        minlength="6"
                        placeholder="${t("reg.passwordPh")}"
                        required
                    >

                    <button class="btn" type="submit">
                        ${t("reg.create")}
                    </button>

                </form>

                <p class="form-switch">
                    ${t("reg.already")}
                    <a onclick="showLogin()">${t("login.button")}</a>
                </p>

            </div>

        </div>
    `;

    document.getElementById("registerForm").onsubmit = async function(e) {

        e.preventDefault();

        const formData = new FormData(this);

        // POST /api/auth/register: always creates a student account
        const result = await registerStudent({
            name: formData.get("name"),
            studentId: formData.get("studentId"),
            email: formData.get("email"),
            password: formData.get("password")
        });

        if (!result.success) {
            alert(result.message);
            return;
        }

        alert(t("reg.success"));

        showLogin();
    };
}

/* header */

function header() {
    document.documentElement.dataset.theme = localStorage.getItem(THEME_KEY) === "dark" ? "dark" : "light";

    const role = currentUser.role || "student";

    return `
        <header class="header">

            <div class="header-logo">
                <img
                    src="assets/kbtu-logo.png"
                    alt="KBTU Logo"
                >
            </div>

            <div class="header-right">

                <div class="user-info">
                    ${t("header.loggedInAs")} ${esc(currentUser.name)}
                    <span class="role-label">
                        ${esc(t("role." + role).toUpperCase())}
                    </span>
                </div>

                ${langSwitcher()}
                ${themeButton()}

                <button class="header-logout" onclick="logout()">
                    ${t("nav.logout")}
                </button>

            </div>

        </header>

        <nav class="nav">

            <button onclick="navigate('dashboard')">
                ${t("nav.home")}
            </button>

            <button onclick="navigate('courses')">
                ${t("nav.courses")}
            </button>

            <button onclick="navigate('search')">
                ${t("nav.search")}
            </button>

            ${role === "student" ? `
                <button onclick="navigate('mycourses')">
                    ${t("nav.myCourses")}
                </button>
            ` : ""}

            <button onclick="navigate('schedule')">
                ${t("nav.schedule")}
            </button>

            <button onclick="navigate('student')">
                ${t("nav.student")}
            </button>

            ${role === "admin" ? `
                <button onclick="navigate('admin')">
                    ${t("nav.admin")}
                </button>
            ` : ""}

        </nav>
    `;
}

/* navigation */

const NAV_ORDER = ["dashboard", "courses", "search", "mycourses", "schedule", "student", "admin", "details"];
let pageAnimation;
let scheduleReveal;
let navigationId = 0;

// Data a page needs from the server before it can be drawn.
function loadPageData(page) {
    const jobs = [];

    if (!CourseAPI.isLoaded()) jobs.push(CourseAPI.load());

    if (page === "student") jobs.push(StudentAPI.load(currentUser));

    if (page === "admin") jobs.push(AdminAPI.load());

    return Promise.all(jobs);
}

async function navigate(page) {
    const id = ++navigationId;
    pageAnimation?.cancel();

    if (!currentUser || !validateAccessToken()) {
        currentUser = null;
        showLogin();
        return;
    }

    // Start loading at once; the page-leave animation runs meanwhile.
    const loading = loadPageData(page);

    const oldMain = app.querySelector("main");
    const motion = page !== currentView && oldMain?.animate &&
        !matchMedia("(prefers-reduced-motion: reduce)").matches;
    const direction = NAV_ORDER.indexOf(page) > NAV_ORDER.indexOf(currentView) ? 1 : -1;

    if (motion) {
        pageAnimation = oldMain.animate(
            [{ transform: "translateX(0)", opacity: 1 },
             { transform: "translateX(" + (-direction * 9) + "vw)", opacity: 0 }],
            { duration: 230, easing: "cubic-bezier(.55,.08,.84,.42)", fill: "forwards" }
        );
        try {
            await pageAnimation.finished;
        } catch {
            return;
        }
        if (id !== navigationId || !oldMain.isConnected || !currentUser) return;
    }

    try {
        await loading;
    } catch (error) {
        if (id !== navigationId || !currentUser) return;   // 401: already on the login page
        showLoadError(page, error);
        return;
    }

    if (id !== navigationId || !currentUser) return;

    scheduleReveal?.abort();
    currentView = page;

    document.title = t("app.title");

    if (page === "dashboard") showDashboard();

    if (page === "courses") showCourses();

    if (page === "search") showSearchPage();

    if (page === "mycourses") showMyCourses();

    if (page === "schedule") showUniversitySchedule();

    if (page === "student") showStudentDashboard();

    if (page === "admin") showAdminPanel();

    if (page === "details") showCourseDetails();

    if (motion && id === navigationId) {
        window.scrollTo(0, 0);
        pageAnimation = app.querySelector("main")?.animate(
            [{ transform: "translateX(" + (direction * 12) + "vw)", opacity: 0 },
             { transform: "translateX(0)", opacity: 1 }],
            { duration: 470, easing: "cubic-bezier(.16,1,.3,1)" }
        );
    }
}

// The server could not be reached (or answered with an error).
function showLoadError(page, error) {
    currentView = page;

    app.innerHTML = `
        ${header()}

        <main class="container">
            <div class="card empty">
                ${esc(errorMessage(error))}
                <br>
                <button class="btn" onclick="navigate('${page}')">
                    ${t("app.retry")}
                </button>
            </div>
        </main>
    `;
}

/* dashboard */

function showDashboard() {

    const registered = myCourses();

    app.innerHTML = `
        ${header()}

        <main class="container">

            <h1 class="page-title">
                ${t("dash.welcome", { name: esc(currentUser.name) })}
            </h1>

            <p class="subtitle">
                ${t("dash.subtitle")}
            </p>

            <div class="grid">

                <div class="card">
                    <p>${t("dash.available")}</p>

                    <div class="stat-number">
                        ${CourseAPI.getAll().length}
                    </div>

                    <button class="btn"
                        onclick="navigate('courses')">
                        ${t("dash.browse")}
                    </button>
                </div>

                <div class="card">
                    <p>${t("dash.registered")}</p>

                    <div class="stat-number">
                        ${registered.length}
                    </div>

                    <button class="btn"
                        onclick="navigate('mycourses')">
                        ${t("dash.viewMy")}
                    </button>
                </div>

                <div class="card">
                    <p>${t("dash.credits")}</p>

                    <div class="stat-number">
                        ${CourseAPI.getTotalCredits(userEmail())}
                    </div>

                    <span class="badge">
                        ${t("dash.semester")}
                    </span>
                </div>

            </div>

            <section class="home-schedule" aria-labelledby="home-schedule-title">
                <h2 id="home-schedule-title">${t("dash.weekly")}</h2>
                <div class="home-schedule-content">${scheduleTable(registered)}</div>
            </section>

        </main>

        <footer class="footer">
            ${t("footer")}
        </footer>
    `;

    const schedule = app.querySelector(".home-schedule");
    if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
        schedule.classList.add("schedule-soft");
        const controller = new AbortController();
        scheduleReveal = controller;
        const heading = schedule.querySelector("h2");

        function revealSchedule() {
            const viewport = document.documentElement.clientHeight;
            const bottom = scrollY + viewport >= document.documentElement.scrollHeight - 2;
            const position = heading.getBoundingClientRect();
            if (position.bottom > 0 && (position.top < viewport * .46 || (bottom && position.top < viewport))) {
                schedule.classList.remove("schedule-soft");
                controller.abort();
            }
        }

        window.addEventListener("scroll", revealSchedule, { passive: true, signal: controller.signal });
        window.addEventListener("resize", revealSchedule, { signal: controller.signal });
        revealSchedule();
    }
}

/* Weekly schedule table */

function scheduleTable(registered, showAll = false) {
    if (registered.length === 0 && !showAll) {
        return `
            <div class="empty">
                ${t("sched.empty")}<br>
                <button class="btn" onclick="navigate('courses')">
                    ${t("sched.registerBtn")}
                </button>
            </div>
        `;
    }

    const times = [...new Set(registered.map(c => c.start))].sort();

    return `
        <div class="schedule-wrapper">
            <table class="weekly-table">
                <thead>
                    <tr>
                        <th>${t("sched.time")}</th>
                        ${DAY_ORDER.map(day => `<th>${t("day." + day)}</th>`).join("")}
                    </tr>
                </thead>
                <tbody>
                    ${times.map(time => `
                        <tr>
                            <td class="time-cell">${time}</td>
                            ${DAY_ORDER.map(day => {
                                const courses = registered.filter(c =>
                                    c.day === day && c.start === time
                                );

                                return `
                                    <td>
                                        ${courses.length
                                            ? courses.map(course => `
                                                <div class="schedule-course">
                                                    <strong>${esc(loc(course.name))}</strong>
                                                    <span>${course.code}</span>
                                                    <span>${timeRange(course)}</span>
                                                    <span>${esc(course.instructor)}</span>
                                                    <span>${roomLabel(course)}</span>
                                                </div>
                                            `).join("")
                                            : `<span class="free-time"> </span>`
                                        }
                                    </td>
                                `;
                            }).join("")}
                        </tr>
                    `).join("")}
                </tbody>
            </table>

            <div class="schedule-mobile">
                ${DAY_ORDER.map(day => {
                    const courses = registered
                        .filter(course => course.day === day)
                        .sort((a, b) => a.start.localeCompare(b.start));

                    if (!courses.length) return "";

                    return `
                        <section class="mobile-day">
                            <h3>${t("day." + day)}</h3>
                            ${courses.map(course => `
                                <article class="schedule-course mobile-course">
                                    <strong>${esc(loc(course.name))}</strong>
                                    <span>${course.code}</span>
                                    <span>${timeRange(course)}</span>
                                    <span>${esc(course.instructor)}</span>
                                    <span>${roomLabel(course)}</span>
                                </article>
                            `).join("")}
                        </section>
                    `;
                }).join("")}
            </div>
        </div>
    `;
}

function showUniversitySchedule() {
    const courses = CourseAPI.getAll();
    app.innerHTML = `
        ${header()}
        <main class="container">
            <h1 class="page-title">${t("schedule.title")}</h1>
            <p class="subtitle">${t("schedule.subtitle")}</p>
            <div class="card schedule-legend"><span class="schedule-dot"></span>${t("schedule.legend")}</div>
            <div class="card">${scheduleTable(courses, true)}</div>
        </main>
        <footer class="footer">${t("footer")}</footer>`;
}

/* course catalog */
const SORT_COLUMNS = [
    ["code", "col.code"],
    ["name", "col.course"],
    ["instructor", "course.instructor"],
    ["credits", "course.credits"],
    ["day", "col.schedule"],
    ["seats", "course.seats"]
];

function sortArrow(key) {

    if (filters.sortBy !== key) return "";

    return filters.sortDir === "desc" ? " ▼" : " ▲";
}

function setSort(key) {

    if (filters.sortBy === key) {

        filters.sortDir = filters.sortDir === "asc" ? "desc" : "asc";

    } else {

        filters.sortBy = key;
        filters.sortDir =
            (key === "credits" || key === "seats") ? "desc" : "asc";
    }

    showCourses();
}

function courseRow(c) {

    const seats = CourseAPI.getSeatsLeft(c.id);

    return `
        <div class="course-row">

            <div class="cell cell-code" data-label="${t("col.code")}">
                ${c.code}
            </div>

            <div class="cell cell-name">
                <strong>${esc(loc(c.name))}</strong>
                <span class="badge">${t("cat." + c.category)}</span>
            </div>

            <div class="cell" data-label="${t("course.instructor")}">
                ${esc(c.instructor)}
            </div>

            <div class="cell" data-label="${t("course.credits")}">
                ${c.credits}
            </div>

            <div class="cell" data-label="${t("col.schedule")}">
                ${t("day." + c.day)}<br>
                <span class="muted">
                    ${timeRange(c)} · ${roomLabel(c)}
                </span>
            </div>

            <div class="cell" data-label="${t("course.seats")}">
                <span class="${seats === 0 ? "seats-full" : ""}">
                    ${seats}
                </span>
            </div>

            <div class="cell cell-action">
                <button class="btn btn-small"
                    onclick="openCourse(${c.id})">
                    ${t("course.viewDetails")}
                </button>
            </div>

        </div>
    `;
}

// Updates only the course rows
function updateCourseList() {

    const list = CourseAPI.search(filters);

    document.getElementById("resultCount").textContent =
        t("filter.results", { count: list.length });

    document.getElementById("courseRows").innerHTML = list.length
        ? list.map(courseRow).join("")
        : `<div class="card empty">${t("course.noResults")}</div>`;
}

function showCourses() {

    const categoryItems = [["all", t("cat.all")]].concat(
        CourseAPI.getCategories().map(cat => [cat, t("cat." + cat)])
    );

    const dayItems = [["all", t("filter.any")]].concat(
        DAY_ORDER.map(day => [day, t("day." + day)])
    );

    const instructorItems = [["all", t("filter.any")]].concat(
        CourseAPI.getInstructors().map(name => [name, name])
    );

    const creditItems = [["all", t("filter.any")]].concat(
        CourseAPI.getCreditOptions().map(n => [n, String(n)])
    );

    const sortItems = SORT_COLUMNS.map(col => [
        col[0],
        t("sort." + col[0])
    ]);

    const directionLabel = filters.sortDir === "desc"
        ? "▼ " + t("sort.desc")
        : "▲ " + t("sort.asc");

    app.innerHTML = `
        ${header()}

        <main class="container">

            <h1 class="page-title">
                ${t("catalog.title")}
            </h1>

            <p class="subtitle">
                ${t("catalog.subtitle")}
            </p>

            <div class="card">

                <div class="filters-grid">

                    <div class="filter-wide">
                        <label for="courseSearch">${t("filter.search")}</label>

                        <input
                            id="courseSearch"
                            placeholder="${t("filter.searchPh")}"
                            value="${esc(filters.term)}"
                        >
                    </div>

                    <div>
                        <label for="categoryFilter">${t("filter.category")}</label>

                        <select id="categoryFilter">
                            ${optionList(categoryItems, filters.category)}
                        </select>
                    </div>

                    <div>
                        <label for="dayFilter">${t("filter.day")}</label>

                        <select id="dayFilter">
                            ${optionList(dayItems, filters.day)}
                        </select>
                    </div>

                    <div>
                        <label for="instructorFilter">${t("filter.instructor")}</label>

                        <select id="instructorFilter">
                            ${optionList(instructorItems, filters.instructor)}
                        </select>
                    </div>

                    <div>
                        <label for="creditsFilter">${t("filter.credits")}</label>

                        <select id="creditsFilter">
                            ${optionList(creditItems, filters.credits)}
                        </select>
                    </div>

                    <div>
                        <label for="sortFilter">${t("filter.sort")}</label>

                        <div class="sort-controls">

                            <select id="sortFilter">
                                ${optionList(sortItems, filters.sortBy)}
                            </select>

                            <button id="sortDirection"
                                class="btn btn-light"
                                type="button">
                                ${directionLabel}
                            </button>

                        </div>
                    </div>

                </div>

                <div class="filter-actions">

                    <label class="checkbox-row">
                        <input
                            id="availableFilter"
                            type="checkbox"
                            ${filters.onlyAvailable ? "checked" : ""}
                        >
                        ${t("filter.onlyAvailable")}
                    </label>

                    <button id="resetFilters" class="btn btn-light">
                        ${t("filter.reset")}
                    </button>

                </div>

            </div>

            <p class="result-count" id="resultCount"></p>

            <div class="course-list-head">

                ${SORT_COLUMNS.map(col => `
                    <button
                        class="sort-btn ${filters.sortBy === col[0] ? "active" : ""}"
                        onclick="setSort('${col[0]}')">
                        ${t(col[1])}${sortArrow(col[0])}
                    </button>
                `).join("")}

                <span></span>

            </div>

            <div class="course-list" id="courseRows"></div>

        </main>

        <footer class="footer">
            ${t("footer")}
        </footer>
    `;

    mountCourseGallery();
    document.getElementById("courseSearch").oninput = function() {
        filters.term = this.value;
        updateCourseList();
    };

    [
        ["categoryFilter", "category"],
        ["dayFilter", "day"],
        ["instructorFilter", "instructor"],
        ["creditsFilter", "credits"]
    ].forEach(pair => {

        document.getElementById(pair[0]).onchange = function() {
            filters[pair[1]] = this.value;
            updateCourseList();
        };
    });

    // Sort field changed from the dropdown: same direction defaults as headers
    document.getElementById("sortFilter").onchange = function() {

        filters.sortBy = this.value;

        filters.sortDir =
            (this.value === "credits" || this.value === "seats")
                ? "desc"
                : "asc";

        showCourses();
    };

    document.getElementById("sortDirection").onclick = function() {

        filters.sortDir = filters.sortDir === "asc" ? "desc" : "asc";

        showCourses();
    };

    document.getElementById("availableFilter").onchange = function() {
        filters.onlyAvailable = this.checked;
        updateCourseList();
    };

    document.getElementById("resetFilters").onclick = function() {
        filters = { ...defaultFilters };
        showCourses();
    };

    updateCourseList();
}

/* courstar turali */

function openCourse(id) {

    selectedCourseId = id;

    navigate("details");
}

function showCourseDetails() {

    const c = CourseAPI.getById(selectedCourseId);

    if (!c) {
        navigate("courses");
        return;
    }

    const isRegistered = CourseAPI
        .getRegisteredIds(userEmail())
        .includes(c.id);

    const seats = CourseAPI.getSeatsLeft(c.id);

    let buttonLabel = t("course.register");

    if (isRegistered) {
        buttonLabel = t("course.already");
    } else if (seats <= 0) {
        buttonLabel = t("course.full");
    }

    app.innerHTML = `
        ${header()}

        <main class="container">

            <button class="btn btn-light"
                onclick="navigate('courses')">
                ${t("course.back")}
            </button>

            <div class="card" style="margin-top:25px">

                <p class="course-code">
                    ${c.code}
                </p>

                <h1 class="page-title">
                    ${esc(loc(c.name))}
                </h1>

                <p class="subtitle">
                    ${t("cat." + c.category)}
                </p>

                <h3>${t("course.description")}</h3>

                <p style="margin:15px 0;line-height:1.7">
                    ${esc(loc(c.description))}
                </p>

                <div class="course-instructor">
                    
                    <img
                        class="instructor-photo"
                         src="${c.id === 21
                        ? 'assets/17515516682151.png'
                        : 'assets/137420f5b9c39bc911e472f5d20f053e.jpg'}"
                        alt="${esc(c.instructor)}"
                    >
                    <div>
                        <span class="instructor-label">${t("course.instructor")}</span>
                        <strong>${esc(c.instructor)}</strong>
                    </div>
                </div>

                <hr>

                <br>

                <p class="course-meta">

                    <strong>${t("course.credits")}:</strong> ${c.credits}<br>

                    <strong>${t("course.day")}:</strong> ${t("day." + c.day)}<br>

                    <strong>${t("course.time")}:</strong> ${timeRange(c)}<br>

                    <strong>${t("course.location")}:</strong> ${roomLabel(c)}

                </p>

                <!-- Every course has one fixed schedule (set by the admin on the server),
                     so there is nothing to choose here: free seats come from the server. -->
                <div class="section-picker">
                    <div class="registration-seats">
                        <span>${t("course.seats")}</span>
                        <strong>${seats}</strong>
                    </div>
                </div>

                ${currentUser.role === "student" ? `
                    <button class="btn"
                        onclick="registerCourse(${c.id})"
                        ${isRegistered || seats <= 0 ? "disabled" : ""}>

                        ${buttonLabel}

                    </button>
                ` : ""}

            </div>

        </main>
    `;
}

/* register */

async function registerCourse(id) {

    if (!requireLocalRole("student")) return;

    const course = CourseAPI.getById(id);

    // Ask the server first (free seats, time conflicts) - nothing is saved yet
    const check = await CourseAPI.canRegister(id);

    if (!check.success) {
        showApiError(check);
        return;
    }

    if (!confirm(t("confirm.register", { name: loc(course.name) }))) {
        return;
    }

    // The server checks everything again in one SQL statement and saves
    const result = await CourseAPI.register(id);

    if (!result.success) {
        showApiError(result);
        if (currentView === "details") showCourseDetails();   // seats may have changed
        return;
    }

    alert(t("msg.registered", { name: loc(course.name) }));

    navigate("mycourses");
}

/* my courses osy jerde tur*/

function showMyCourses() {

    const registered = myCourses();

    app.innerHTML = `
        ${header()}

        <main class="container">

            <h1 class="page-title">
                ${t("mycourses.title")}
            </h1>

            <p class="subtitle">
                ${t("mycourses.subtitle")}
            </p>

            ${registered.length ? `

                <div class="grid">

                    ${registered.map(c => `

                        <div class="card">

                            <p class="course-code">
                                ${c.code}
                            </p>

                            <h3>${esc(loc(c.name))}</h3>

                            <p class="course-meta">

                                ${esc(c.instructor)}<br>

                                ${t("day." + c.day)} | ${timeRange(c)}<br>

                                ${t("course.credits")}: ${c.credits}

                            </p>

                            <span class="badge">
                                ${t("course.registeredBadge")}
                            </span>

                            <br>

                            <button class="btn btn-light"
                                onclick="unregisterCourse(${c.id})">
                                ${t("course.unregister")}
                            </button>

                        </div>

                    `).join("")}

                </div>

            ` : `

                <div class="card empty">

                    ${t("mycourses.none")}

                    <br>

                    <button class="btn"
                        onclick="navigate('courses')">
                        ${t("dash.browse")}
                    </button>

                </div>

            `}

        </main>

        <footer class="footer">
            ${t("footer")}
        </footer>
    `;
}

/* registerdi kaitaru*/

async function unregisterCourse(id) {

    if (!requireLocalRole("student")) return;

    if (!confirm(t("confirm.unregister"))) {
        return;
    }

    // DELETE /api/me/registrations/{id}
    const result = await CourseAPI.unregister(id);

    if (!result.success) {
        showApiError(result);
        return;
    }

    showMyCourses();
}

/* logout */

function logout() {

    logoutUser();

    currentUser = null;

    showLogin();
}


document.title = t("app.title");

if (currentUser) {

    navigate("dashboard");

} else {

    showLogin();

}


// Original pictograms keyed by course code so filtering and sorting cannot swap marks.
function courseMark(code) {
    const paths = {
        CS101: "M19 13 7 24l12 11 M29 13l12 11-12 11 M27 8l-6 32",
        CS205: "M8 13a16 6 0 1 0 32 0a16 6 0 1 0-32 0v22a16 6 0 0 0 32 0V13 M8 24a16 6 0 0 0 32 0",
        MATH101: "M6 38h36 M12 42V6 M7 31C22 31 21 7 40 8 M21 27v11m5-17v17m5-23v23m5-27v27",
        ENG102: "M24 15Q17 9 5 11v25q12-2 19 4 7-6 19-4V11q-12-2-19 4v25 M11 19l7 1m-7 5 7 1m12-6 7-1m-7 7 7-1",
        CS310: "M24 8 8 19l6 18h20l6-18z M8 19l16 8 16-8M24 8v19L14 37m10-10 10 10 M20 24l4-3 4 3v5l-4 3-4-3z",
        STAT201: "M5 37h38 M10 32v-6m7 6V19m7 13V11m7 21V19m7 13v-6 M5 23C15 23 16 6 24 6s9 17 19 17",
        KAZ101: "M24 42V24C21 8 5 8 6 20c1 9 13 6 10 0-1-3-5-2-4 0 M24 24C27 8 43 8 42 20c-1 9-13 6-10 0 1-3 5-2 4 0 M24 37l-9-6m9 6 9-6M24 5l3 4-3 4-3-4z",
        RUS101: "M10 39 34 8q10 15-5 22l-14 3z M17 30l3-13 14-9 M24 22l9 2 M5 42h35",
        PHYS101: "M5 24a19 7 0 1 0 38 0a19 7 0 1 0-38 0 M15 8C4 14 24 46 33 40S24 2 15 8 M33 8C44 14 24 46 15 40S24 2 33 8 M23 24h2",
        ECON101: "M9 6v33h33M13 10q8 18 26 24M13 34q17-7 26-24M24 24v15M9 24h15",
        UX201: "M7 8h34v22H7zM7 15h34M13 21h7M25 21l14 13-8 1-4 7z",
        CS220: "M5 8h38v32H5zM5 16h38M11 12h1m4 0h1M18 23l-6 5 6 5m12-10 6 5-6 5m-4-12-4 14",
        MATH202: "M8 39 18 9h23L31 39zM13 24h23M19 39 29 9M8 39l30-27m-8 0h8v8",
        CS240: "M12 12h24v24H12zM19 19h10v10H19zM17 6v6m7-6v6m7-6v6M17 36v6m7-6v6m7-6v6M6 17h6m-6 7h6m-6 7h6m24-14h6m-6 7h6m-6 7h6",
        CS330: "M24 5 40 11v12q-2 12-16 20Q10 35 8 23V11z M17 21h14v11H17zM20 21v-4a4 4 0 0 1 8 0v4M24 26v2",
        CS250: "M20 5h8v8h-8zM5 34h8v8H5zm15 0h8v8h-8zm15 0h8v8h-8zM24 13v21M9 34V23h30v11",
        MATH301: "M8 24a11 11 0 1 0 22 0a11 11 0 1 0-22 0M18 24a11 11 0 1 0 22 0a11 11 0 1 0-22 0M22 17v14m4-14v14M5 7H2v34h3M43 7h3v34h-3",
        ECON201: "M5 24a19 19 0 1 0 38 0a19 19 0 1 0-38 0M24 5q-16 19 0 38 16-19 0-38M6 24h36M9 13q15 6 30 0M9 35q15-6 30 0",
        DES101: "M24 5 41 25 31 38H17L7 25zM24 5v17M21 25a3 3 0 1 0 6 0a3 3 0 1 0-6 0M16 42h16",
        PHYS201: "M24 6 6 38h36zM3 18l12 5 14-2 15-6M29 21l15 3M29 21l15 12",
        INFT3107: "M24 5 43 15 24 25 5 15zM5 24l19 10 19-10M5 33l19 10 19-10"
    };
    return `<svg viewBox="0 0 48 48" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[code] || paths.INFT3107}"/></svg>`;
}

function mountCourseGallery() {
    const courses = CourseAPI.getAll();
    if (!courses.length) return;
    const section = document.createElement("section");
    section.className = "campus-gallery";
    section.style.height = (100 + courses.length * 36) + "svh";
    section.innerHTML = `
        <div class="campus-pin">
            <div class="campus-model"><canvas aria-hidden="true"></canvas><b>KBTU</b></div>
            <div class="campus-info">
                <div class="campus-meta"></div>
                <div class="campus-copy"></div>
                <div class="campus-controls">
                    <button aria-label="${esc(t('nav.courses'))} −">←</button>
                    <output></output>
                    <button aria-label="${esc(t('nav.courses'))} +">→</button>
                </div>
            </div>
            <div class="campus-shelf"><div class="campus-strip"></div></div>
        </div>`;
    app.querySelector("main").after(section);
    const get = selector => section.querySelector(selector);
    const canvas = get("canvas");
    const model = window.createCampus && canvas.getContext("webgl2", {antialias:true,alpha:true})
        ? window.createCampus(canvas) : null;
    const ctx = model ? null : canvas.getContext("2d");
    const strip = get(".campus-strip");
    const copy = get(".campus-copy");
    const controls = get(".campus-controls").querySelectorAll("button");
    const reduced = matchMedia("(prefers-reduced-motion: reduce)");
    const colors = ["#142744","#842637","#262525","#244c43","#504283","#844224"];
    let current = -1;
    let frame = 0;

    function select(index) {
        const distance = section.offsetHeight - get(".campus-pin").offsetHeight;
        window.scrollTo({top: scrollY + section.getBoundingClientRect().top +
            distance * index / Math.max(1, courses.length - 1), behavior: "instant"});
    }

    courses.forEach((course, index) => {
        const cover = document.createElement("button");
        cover.className = "campus-cover";
        cover.style.backgroundColor = colors[index % colors.length];
        cover.title = loc(course.name);
        cover.setAttribute("aria-label", cover.title);
        cover.innerHTML = `<small>KBTU</small>${courseMark(course.code)}<small>${esc(course.code)}</small>`;
        cover.onclick = () => select(index);
        strip.append(cover);
    });
    controls[0].onclick = () => select(Math.max(0,current-1));
    controls[1].onclick = () => select(Math.min(courses.length-1,current+1));

    // Architectural volumes in model coordinates, with y pointing upwards.
    const solids = [];
    function box(x,y,z,w,h,d,tone) {
        solids.push({x,y,z,w,h,d,tone});
    }
    box(0,2,0,14,4,5,43);
    box(0,4,0,14.4,.25,5.3,72);
    box(0,4.35,0,9,.7,5,40);
    for (const side of [-1,1]) {
        for (let i=0;i<3;i++) box(0,.09+i*.16,side*3,10-i*.25,.18,3-i*.48,64);
        for (let i=-9;i<=9;i++) {
            for (let row=0;row<3;row++) box(i*.7,.85+row*1.13,side*2.52,.32,.72,.08,7);
        }
        for (let i=0;i<10;i++) {
            const x=(i-4.5)*.9;
            box(x,2.26,side*3.22,.34,3.54,.36,83);
            box(x,.56,side*3.22,.51,.22,.51,65);
            box(x,4,side*3.22,.53,.22,.53,98);
        }
        box(0,4.36,side*2.95,9.55,.55,1.22,53);
        box(0,4.7,side*2.95,9.86,.16,1.45,105);
        for (let k=-2;k<=2;k++) for(let row=0;row<3;row++)
            box(side*7.02,.85+row*1.13,k*.8,.08,.7,.32,8);
    }
    box(0,5.12,0,.07,1.05,.07,35);
    box(.4,5.45,0,.8,.42,.04,59);

    function draw(angle) {
        const w=canvas.width,h=canvas.height;
        const scale=Math.min(w/17.8,h/10);
        const c=Math.cos(angle),s=Math.sin(angle);
        ctx.clearRect(0,0,w,h);
        const faces=[];
        for(const b of solids) {
            const points=[];
            for(let i=0;i<8;i++) {
                const x=b.x+(i&1 ? .5 : -.5)*b.w;
                const y=b.y+(i&2 ? .5 : -.5)*b.h-2.4;
                const z=b.z+(i&4 ? .5 : -.5)*b.d;
                const depth=z*c-x*s;
                points.push([w/2+(x*c+z*s)*scale,h/2+(.32*depth-.948*y)*scale,.948*depth+.32*y]);
            }
            for(const [indices,light] of [
                [c>=0?[4,5,7,6]:[0,1,3,2],.53+.32*c],
                [s>=0?[0,4,6,2]:[1,5,7,3],.52-.31*s],
                [[2,3,7,6],1.38]
            ]) {
                const vertices=indices.map(i=>points[i]);
                faces.push({vertices,depth:vertices.reduce((sum,p)=>sum+p[2],0),shade:Math.round(b.tone*light)});
            }
        }
        faces.sort((a,b)=>a.depth-b.depth);
        for(const {vertices,shade} of faces) {
            ctx.beginPath();
            vertices.forEach(([x,y])=>ctx.lineTo(x,y));
            ctx.closePath();
            ctx.fillStyle="rgb("+shade+","+shade+","+(shade+2)+")";
            ctx.fill();
        }
    }

    let yaw = 0, pitch = 0, targetYaw = 0, targetPitch = 0;
    const modelArea = get(".campus-model");
    modelArea.addEventListener("pointermove", event => {
        if (reduced.matches || event.pointerType === "touch") return;
        const rect = modelArea.getBoundingClientRect();
        targetYaw = (.5 - (event.clientX - rect.left) / rect.width) * .8;
        targetPitch = ((event.clientY - rect.top) / rect.height - .5) * .38;
        queue();
    });
    modelArea.addEventListener("pointerleave", () => {
        targetYaw = targetPitch = 0;
        queue();
    });
    let eased = null;
    let lastTime = 0;
    function update(now = performance.now()) {
        frame=0;
        const bounds = section.getBoundingClientRect();
        if (bounds.top > innerHeight || bounds.bottom < 0) return;
        const distance=section.offsetHeight-get(".campus-pin").offsetHeight;
        const progress=Math.max(0,Math.min(1,-section.getBoundingClientRect().top/Math.max(1,distance)));
        const dt = Math.max(0, Math.min(64, now - lastTime));
        lastTime = now;
        if (eased === null || reduced.matches) eased = progress;
        else eased += (progress - eased) * (1 - Math.exp(-dt / 128));
        if (Math.abs(progress - eased) < .00008) eased = progress;
        else queue();
        const position=eased*(courses.length-1);
        const index=Math.round(position);
        const step=strip.firstElementChild.offsetWidth+10;
        strip.style.transform="translateX("+(-((reduced.matches?index:position)+.5)*step+5)+"px)";
        const angle = -.42 + (reduced.matches ? 0 : eased * Math.PI * 2);
        const follow = 1 - Math.exp(-dt / 115);
        yaw += (targetYaw - yaw) * follow;
        pitch += (targetPitch - pitch) * follow;
        if (Math.abs(yaw-targetYaw) + Math.abs(pitch-targetPitch) > .0005) queue();
        if (model) model.draw(angle + yaw, pitch);
        else if (ctx) draw(angle + yaw);
        for (let i = 0; i < strip.children.length; i++) {
            const offset = Math.max(-1, Math.min(1, (i-position)/3));
            strip.children[i].style.transform = "perspective(550px) rotateY(" + (-offset*25) +
                "deg) translateY(" + (offset*offset*7) + "%)";
        }
        if(index===current) return;
        if(current>=0) strip.children[current].removeAttribute("aria-current");
        current=index;
        strip.children[index].setAttribute("aria-current","true");
        const course=courses[index];
        get(".campus-meta").textContent=course.code+"  ·  "+course.instructor+"  ·  "+t("course.credits")+" "+course.credits;
        copy.innerHTML=`<h2><button>${esc(loc(course.name))}</button></h2>
            <p>${esc(loc(course.description))}</p>`;
        copy.querySelector("button").onclick=()=>openCourse(course.id);
        get("output").textContent=(index+1)+" / "+courses.length;
        controls[0].disabled=index===0;
        controls[1].disabled=index===courses.length-1;
        copy.getAnimations().forEach(animation => animation.cancel());
        if(!reduced.matches) copy.animate([{opacity:.2,filter:"blur(8px)"},{opacity:1,filter:"none"}],{duration:380,easing:"cubic-bezier(.2,.65,.25,1)"});
    }
    function queue() {
        if(!frame) frame=requestAnimationFrame(update);
    }
    const resize=new ResizeObserver(()=>{
        const ratio=Math.min(devicePixelRatio,2);
        if (model) model.resize(canvas.clientWidth, canvas.clientHeight);
        else {
            canvas.width=Math.round(canvas.clientWidth*ratio);
            canvas.height=Math.round(canvas.clientHeight*ratio);
        }
        queue();
    });
    resize.observe(canvas);
    window.addEventListener("scroll",queue,{passive:true});
    const cleanup=new MutationObserver(()=>{
        if(section.isConnected) return;
        model?.dispose();
        window.removeEventListener("scroll",queue);
        resize.disconnect();
        cleanup.disconnect();
        cancelAnimationFrame(frame);
    });
    cleanup.observe(app,{childList:true});
    update();
}

// Ease wheel input while keeping keyboard, touch and nested scroll areas native.
(function smoothWheel() {
    const reduced = matchMedia("(prefers-reduced-motion: reduce)");
    let frame = 0;
    let target = 0;
    let position = 0;
    let previous = 0;

    function stop() {
        cancelAnimationFrame(frame);
        frame = 0;
    }

    function advance(now) {
        if (reduced.matches || Math.abs(scrollY - position) > 2) {
            stop();
            return;
        }
        const dt = Math.min(64, Math.max(1, now - previous));
        previous = now;
        position += (target - position) * (1 - Math.exp(-dt / 92));
        if (Math.abs(target - position) < .6) position = target;
        window.scrollTo({ top: position, behavior: "instant" });
        frame = position === target ? 0 : requestAnimationFrame(advance);
    }

    window.addEventListener("wheel", event => {
        if (reduced.matches || !event.cancelable || event.defaultPrevented ||
            event.ctrlKey || event.metaKey || event.shiftKey ||
            Math.abs(event.deltaX) >= Math.abs(event.deltaY)) return;
        for (const node of event.composedPath()) {
            if (!(node instanceof Element) || node === document.body) break;
            if (node.matches("select, textarea") ||
                (node.scrollHeight > node.clientHeight && /auto|scroll/.test(getComputedStyle(node).overflowY))) return;
        }
        const limit = Math.max(0, document.documentElement.scrollHeight - innerHeight);
        if (!limit) return;
        event.preventDefault();
        const unit = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? innerHeight : 1;
        if (!frame) {
            position = target = scrollY;
            previous = performance.now();
        }
        const delta = event.deltaY * unit * .84;
        if ((target - position) * delta < 0) target = position;
        target = Math.max(0, Math.min(limit, target + delta));
        if (!frame) frame = requestAnimationFrame(advance);
    }, { passive: false });
    window.addEventListener("pointerdown", stop, true);
    window.addEventListener("keydown", stop, true);
})();
