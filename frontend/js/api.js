/* =================================
   COURSES AND REGISTRATIONS (through the backend API)

   The course catalogue and "my courses" come from the server:
     GET    /api/courses                       - catalogue with free seats
     GET    /api/me/registrations              - my courses of the current term
     POST   /api/me/registrations/check        - can I enroll? (nothing is saved)
     POST   /api/me/registrations {courseId}   - enroll
     DELETE /api/me/registrations/{courseId}   - cancel

   Free seats and time conflicts are checked by the SERVER in one SQL
   statement, so two students can never take the last seat together.

   The pages read from a small in-memory copy (CourseAPI.load() fills it),
   so drawing a page stays synchronous and fast.
   ================================= */

const DAY_ORDER = ["mon", "tue", "wed", "thu", "fri"];

function timeToMinutes(value) {
    const parts = value.split(":");

    return Number(parts[0]) * 60 + Number(parts[1]);
}

// In-memory copy of the server data
const courseCache = {
    courses: [],        // CourseOut[] (with seatsLeft)
    myIds: [],          // ids of my courses in the current term
    term: null,         // current term {id, year, season, isCurrent}
    loaded: false
};

// =================================
// PUBLIC API
// =================================
const CourseAPI = {

    // Loads the catalogue (and my courses for a student) from the server.
    async load() {
        const courses = await ApiClient.get("/courses");
        courseCache.courses = courses || [];

        const user = typeof getLocalCurrentUser === "function" ? getLocalCurrentUser() : null;

        if (user && user.role === "student") {
            const mine = await ApiClient.get("/me/registrations");
            courseCache.myIds = mine.courses.map(course => course.id);
            courseCache.term = mine.term;
        } else {
            courseCache.myIds = [];
            courseCache.term = null;
        }

        courseCache.loaded = true;
    },

    reset() {
        courseCache.courses = [];
        courseCache.myIds = [];
        courseCache.term = null;
        courseCache.loaded = false;
    },

    isLoaded() {
        return courseCache.loaded;
    },

    currentTerm() {
        return courseCache.term;
    },

    getAll() {
        return courseCache.courses;
    },

    getById(id) {
        return courseCache.courses.find(course => course.id === id) || null;
    },

    getCategories() {
        return [...new Set(courseCache.courses.map(course => course.category))];
    },

    getInstructors() {
        return [...new Set(courseCache.courses.map(course => course.instructor))].sort();
    },

    getCreditOptions() {
        return [...new Set(courseCache.courses.map(course => course.credits))]
            .sort((a, b) => a - b);
    },

    // Counted by the server (registrations of the current term)
    getSeatsLeft(id) {
        const course = this.getById(id);

        return course ? course.seatsLeft : 0;
    },

    // The server knows who I am from the token, so the e-mail is not needed.
    getRegisteredIds() {
        return courseCache.myIds;
    },

    // Every course has one fixed schedule (day, time, room, instructor).
    getSection(email, id) {
        return this.getById(id);
    },

    getTotalCredits() {
        return courseCache.courses
            .filter(course => courseCache.myIds.includes(course.id))
            .reduce((total, course) => total + course.credits, 0);
    },

    // filterlar: { term, category, day, instructor, credits, onlyAvailable, sortBy, sortDir }
    // Filters the loaded catalogue in the browser so typing in the search box
    // is instant. The same search exists on the server: GET /api/courses?term=...
    search(filters) {
        const f = filters || {};
        const term = (f.term || "").trim().toLowerCase();

        const list = courseCache.courses.filter(course => {

            if (term) {
                const haystack = [
                    course.code,
                    course.instructor,
                    course.name.en,
                    course.name.ru,
                    course.name.kk
                ].join(" ").toLowerCase();

                if (!haystack.includes(term)) return false;
            }

            if (f.category && f.category !== "all" &&
                course.category !== f.category) return false;

            if (f.day && f.day !== "all" &&
                course.day !== f.day) return false;

            if (f.instructor && f.instructor !== "all" &&
                course.instructor !== f.instructor) return false;

            if (f.credits && f.credits !== "all" &&
                course.credits !== Number(f.credits)) return false;

            if (f.onlyAvailable && course.seatsLeft <= 0) return false;

            return true;
        });

        const sortBy = f.sortBy || "code";
        const direction = f.sortDir === "desc" ? -1 : 1;

        const byCode = (a, b) =>
            a.code.localeCompare(b.code, "en", { numeric: true });

        const comparators = {
            code: byCode,

            name: (a, b) =>
                loc(a.name).localeCompare(loc(b.name), currentLang),

            instructor: (a, b) =>
                a.instructor.localeCompare(b.instructor, "en"),

            credits: (a, b) => a.credits - b.credits,

            seats: (a, b) => a.seatsLeft - b.seatsLeft,

            // day of week first, then start time
            day: (a, b) =>
                DAY_ORDER.indexOf(a.day) - DAY_ORDER.indexOf(b.day) ||
                timeToMinutes(a.start) - timeToMinutes(b.start)
        };

        const compare = comparators[sortBy] || byCode;

        list.sort((a, b) => direction * compare(a, b) || byCode(a, b));

        return list;
    },

    // barlygyn tekseredy saktamai aq: the server checks seats and conflicts
    async canRegister(id) {
        try {
            await ApiClient.post("/me/registrations/check", { courseId: id });
            return { success: true };
        } catch (error) {
            return { success: false, message: errorMessage(error) };
        }
    },

    async register(id) {
        try {
            await ApiClient.post("/me/registrations", { courseId: id });
        } catch (error) {
            await this.load().catch(() => {});   // seats may have changed
            return { success: false, message: errorMessage(error) };
        }

        await this.load();
        return { success: true };
    },

    async unregister(id) {
        try {
            await ApiClient.delete("/me/registrations/" + id);
        } catch (error) {
            return { success: false, message: errorMessage(error) };
        }

        await this.load();
        return { success: true };
    }
};
