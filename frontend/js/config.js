/* Where the backend API runs.
   Start the backend first: in backend/ run "uvicorn app.main:app --reload".
   If the backend runs on another address, change apiBase here. */
window.KBTU_CONFIG = {
    apiBase: "http://127.0.0.1:8000/api"
};
