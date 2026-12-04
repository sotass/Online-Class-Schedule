"""SQLAlchemy engine, session factory and the declarative Base."""

from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    """Base class for all ORM models."""


def _create_engine(url: str) -> Engine:
    is_sqlite = url.startswith("sqlite")
    # FastAPI may use the session from a worker thread, so SQLite's
    # same-thread check has to be disabled.
    connect_args = {"check_same_thread": False} if is_sqlite else {}
    new_engine = create_engine(url, connect_args=connect_args)

    if is_sqlite:
        @event.listens_for(new_engine, "connect")
        def _enable_foreign_keys(dbapi_connection, _record) -> None:
            # SQLite ignores FOREIGN KEY constraints unless this is enabled
            # for every new connection.
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return new_engine


engine = _create_engine(get_settings().database_url)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """FastAPI dependency: one database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables that do not exist yet and upgrade an older kbtu.db."""
    import app.models  # noqa: F401  - registers the models on Base.metadata

    Base.metadata.create_all(bind=engine)
    _upgrade_registrations_to_terms()


def _upgrade_registrations_to_terms() -> None:
    """Stage 3 migration: registrations got a term_id column.

    A database created by stage 1/2 has registrations without a term. SQLite
    cannot change a UNIQUE constraint in place, so the table is rebuilt and
    every old registration is put into the current term (the term of today's
    date is created and made current if there is none). Runs once; a database
    that already has term_id is left untouched.
    """
    from datetime import date

    from sqlalchemy import inspect, text

    from app.grading import season_for_month

    columns = {c["name"] for c in inspect(engine).get_columns("registrations")}
    if "term_id" in columns:
        return

    with engine.begin() as conn:
        term_id = conn.execute(text("SELECT id FROM academic_terms WHERE is_current = 1")).scalar()
        if term_id is None:
            today = date.today()
            season = season_for_month(today.month)
            term_id = conn.execute(text("SELECT id FROM academic_terms WHERE year = :y AND season = :s"),
                                   {"y": today.year, "s": season}).scalar()
            if term_id is None:
                term_id = conn.execute(
                    text("INSERT INTO academic_terms (year, season, is_current, created_at) "
                         "VALUES (:y, :s, 0, CURRENT_TIMESTAMP)"), {"y": today.year, "s": season}
                ).lastrowid
            conn.execute(text("UPDATE academic_terms SET is_current = 1 WHERE id = :id"), {"id": term_id})

        conn.execute(text("PRAGMA foreign_keys=OFF"))
        conn.execute(text("ALTER TABLE registrations RENAME TO registrations_stage2"))
        # SQLite keeps index names on the renamed table: drop them so create_all can recreate them.
        for (name,) in conn.execute(text(
                "SELECT name FROM sqlite_master WHERE type = 'index' AND tbl_name = 'registrations_stage2' "
                "AND sql IS NOT NULL")).all():
            conn.execute(text(f'DROP INDEX "{name}"'))
        Base.metadata.tables["registrations"].create(conn)
        conn.execute(text(
            "INSERT INTO registrations (id, user_id, course_id, term_id, created_at) "
            "SELECT id, user_id, course_id, :term_id, created_at FROM registrations_stage2"
        ), {"term_id": term_id})
        conn.execute(text("DROP TABLE registrations_stage2"))
        conn.execute(text("PRAGMA foreign_keys=ON"))


def close_db() -> None:
    """Close every pooled connection (called on shutdown and after tests).

    Without this, idle SQLite connections are only closed by the garbage
    collector, which Python 3.13+ reports as a ResourceWarning.
    """
    engine.dispose()
