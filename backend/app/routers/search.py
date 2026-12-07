"""Global search: GET /api/search?q=... (any logged-in user).

Returns courses and teachers for everybody; students only for admins."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import Lang, SearchOut
from app.services import search as search_service

router = APIRouter(prefix="/search", tags=["search"])


@router.get("", response_model=SearchOut)
def global_search(
    q: str = Query("", max_length=100, description="Text to find in courses, teachers and (admins) students"),
    lang: Lang = Query("en", description="Language used when sorting course names"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SearchOut:
    return search_service.search(db, q, user, lang)
