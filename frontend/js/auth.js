/* =================================
   AUTHENTICATION (through the backend API)

   - Passwords are checked only on the server (PBKDF2 hashes).
     The browser never stores a password.
   - The server returns a JWT access token (30 minutes). It is kept in
     sessionStorage by TokenStore (js/http.js) and sent with every request.
   - 3 wrong passwords lock the email for 5 minutes: the server decides
     this and answers 429 auth.locked.
   ================================= */

const USER_KEY = "kbtu_current_user";

// The old offline version kept demo users (with passwords), sessions and
// registrations in localStorage. Remove them: the server is the only source now.
["users", "currentUser", "kbtu_session", "kbtu_login_attempts",
 "kbtu_registrations", "kbtu_sections"].forEach(key => {
    try {
        localStorage.removeItem(key);
    } catch (error) {
        // storage unavailable - nothing to remove
    }
});

function saveCurrentUser(user) {
    try {
        sessionStorage.setItem(USER_KEY, JSON.stringify(user));
    } catch (error) {
        // storage unavailable: the user stays logged in until refresh
    }
}

function readCurrentUser() {
    try {
        return JSON.parse(sessionStorage.getItem(USER_KEY));
    } catch (error) {
        return null;
    }
}

/* userdi autentifikatsiyalau: POST /api/auth/login */
async function loginUser(email, password) {
    try {
        const data = await ApiClient.post(
            "/auth/login",
            { email: email.trim(), password: password },
            { auth: false }
        );

        TokenStore.set(data.access_token, data.expires_in);
        saveCurrentUser(data.user);

        return { success: true, user: data.user };
    } catch (error) {
        return { success: false, message: errorMessage(error) };
    }
}

/* jana studentti registratsiyalau: POST /api/auth/register (always a student) */
async function registerStudent(userData) {
    try {
        await ApiClient.post("/auth/register", {
            name: userData.name.trim(),
            studentId: userData.studentId.trim(),
            email: userData.email.trim(),
            password: userData.password
        }, { auth: false });

        return { success: true };
    } catch (error) {
        return { success: false, message: errorMessage(error) };
    }
}

/* tokendi validatsiya etu (only the expiry time; the server checks the rest) */
function validateAccessToken() {
    const status = TokenStore.status();

    if (status === "valid") {
        return true;
    }

    if (status === "expired") {
        logoutUser();
        alert(t("auth.sessionExpired"));
    }

    return false;
}

/* userdi alu */
function getLocalCurrentUser() {
    if (TokenStore.status() !== "valid") {
        return null;
    }

    return readCurrentUser();
}

function getCurrentUserRole() {
    const user = getLocalCurrentUser();

    return user ? user.role : null;
}

function hasLocalRole(...allowedRoles) {
    const role = getCurrentUserRole();

    return role !== null && allowedRoles.includes(role);
}

/* The real check is on the server (403 auth.denied); this only avoids
   sending requests that are sure to be refused. */
function requireLocalRole(...allowedRoles) {
    if (!validateAccessToken()) {
        alert(t("auth.loginFirst"));

        if (typeof showLogin === "function") {
            showLogin();
        }

        return false;
    }

    if (!hasLocalRole(...allowedRoles)) {
        alert(t("auth.denied"));
        return false;
    }

    return true;
}

/* logout: the server revokes the token (POST /api/auth/logout).
   The request reads the token before it is cleared below. */
function logoutUser() {
    if (TokenStore.status() === "valid") {
        ApiClient.post("/auth/logout", undefined, { notifyUnauthorized: false })
            .catch(() => { /* the token is dropped locally anyway */ });
    }

    TokenStore.clear();

    try {
        sessionStorage.removeItem(USER_KEY);
    } catch (error) {
        // ignore
    }

    if (typeof CourseAPI !== "undefined") {
        CourseAPI.reset();
    }
}
