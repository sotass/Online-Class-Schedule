/* =================================
   GLOBAL SEARCH (final)

   One search box, three kinds of data, answered by the server:
     GET /api/search?q=...&lang=...
       courses  - code, instructor, name in EN / RU / KK
       teachers - name, department, position, office, course codes
       students - name, e-mail, student ID (the server sends these to ADMINS only)
   ================================= */

const searchState = {
    q: "",
    result: null,       // last SearchOut from the server, or {error}
    timer: null,
    requestId: 0
};

function showSearchPage() {
    const isAdmin = currentUser.role === "admin";

    app.innerHTML = `
        ${header()}

        <main class="container">

            <h1 class="page-title">${t("search.title")}</h1>

            <p class="subtitle">
                ${t(isAdmin ? "search.subtitleAdmin" : "search.subtitle")}
            </p>

            <div class="card">
                <label for="globalSearch">${t("search.label")}</label>
                <input
                    id="globalSearch"
                    type="search"
                    autocomplete="off"
                    placeholder="${t(isAdmin ? "search.placeholderAdmin" : "search.placeholder")}"
                    value="${esc(searchState.q)}"
                >
            </div>

            <div id="searchResults">${searchResultsHtml()}</div>

        </main>
    `;

    const input = document.getElementById("globalSearch");

    input.addEventListener("input", () => {
        searchState.q = input.value;
        clearTimeout(searchState.timer);
        searchState.timer = setTimeout(runSearch, 250);   // wait until typing stops
    });

    input.focus();
    input.setSelectionRange(input.value.length, input.value.length);

    // After a language switch the page is drawn again: refresh course-name order.
    if (searchState.q.trim()) runSearch();
}

async function runSearch() {
    const id = ++searchState.requestId;
    const q = searchState.q.trim();

    if (!q) {
        searchState.result = null;
    } else {
        try {
            const result = await ApiClient.get(
                "/search?q=" + encodeURIComponent(q) + "&lang=" + encodeURIComponent(currentLang)
            );
            if (id !== searchState.requestId) return;   // an older answer came late
            searchState.result = result;
        } catch (error) {
            if (id !== searchState.requestId || !currentUser) return;
            searchState.result = { error: errorMessage(error) };
        }
    }

    const box = document.getElementById("searchResults");
    if (box && currentView === "search") box.innerHTML = searchResultsHtml();
}

function searchResultsHtml() {
    const r = searchState.result;

    if (!searchState.q.trim() || !r) {
        return `<div class="card empty">${t("search.hint")}</div>`;
    }

    if (r.error) {
        return `<div class="card empty">${esc(r.error)}</div>`;
    }

    const total = r.courses.length + r.teachers.length + (r.students ? r.students.length : 0);

    if (total === 0) {
        return `<div class="card empty">${t("search.none", { q: esc(r.query) })}</div>`;
    }

    return searchCoursesHtml(r.courses) + searchTeachersHtml(r.teachers) +
        (r.students ? searchStudentsHtml(r.students) : "");
}

function searchSectionTitle(key, count) {
    return `<h2 class="search-section">${t(key)} <span class="search-count">${count}</span></h2>`;
}

function searchCoursesHtml(courses) {
    return `
        ${searchSectionTitle("search.courses", courses.length)}
        ${courses.length
            ? `<div class="course-list">${courses.map(courseRow).join("")}</div>`
            : `<div class="card empty">${t("course.noResults")}</div>`}
    `;
}

function searchTeachersHtml(teachers) {
    return `
        ${searchSectionTitle("search.teachers", teachers.length)}
        ${teachers.length ? `
            <div class="search-grid">
                ${teachers.map(teacher => `
                    <div class="card search-card">
                        <strong>${esc(teacher.name)}</strong>
                        ${teacher.position ? `<div class="muted">${esc(loc(teacher.position))}</div>` : ""}
                        ${teacher.department ? `<div>${esc(loc(teacher.department))}</div>` : ""}
                        ${teacher.office ? `<div class="muted">${t("search.office")}: ${esc(teacher.office)}</div>` : ""}
                        <div class="search-chips">
                            ${teacher.courses.map(code => `
                                <button class="btn btn-small" onclick="openCourseByCode('${esc(code)}')">${esc(code)}</button>
                            `).join("")}
                        </div>
                    </div>
                `).join("")}
            </div>
        ` : `<div class="card empty">${t("search.noTeachers")}</div>`}
    `;
}

function searchStudentsHtml(students) {
    return `
        ${searchSectionTitle("search.students", students.length)}
        ${students.length ? `
            <div class="card">
                <div class="sd-table-wrap">
                    <table class="sd-table">
                        <thead><tr>
                            <th>${t("adm.col.name")}</th>
                            <th>${t("adm.col.email")}</th>
                            <th>${t("adm.col.studentId")}</th>
                        </tr></thead>
                        <tbody>
                            ${students.map(s => `
                                <tr>
                                    <td>${esc(s.name)}</td>
                                    <td>${esc(s.email)}</td>
                                    <td>${esc(s.studentId || "")}</td>
                                </tr>
                            `).join("")}
                        </tbody>
                    </table>
                </div>
            </div>
        ` : `<div class="card empty">${t("search.noStudents")}</div>`}
    `;
}

function openCourseByCode(code) {
    const course = CourseAPI.getAll().find(c => c.code === code);
    if (course) openCourse(course.id);
}
