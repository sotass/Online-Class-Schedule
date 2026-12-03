"""Grade scale and GPA rules (pure Python: no database, no web framework).

KBTU-style 4.0 scale. GPA is the credit-weighted mean of grade points:

    GPA = sum(points(grade) * credits) / sum(credits)

* every graded course counts in the GPA, including F (0.00 points);
* credits are *earned* only for passing grades (anything except F);
* GPA is rounded half-up to two decimals, as shown to students;
* no grades -> GPA is None (shown as "—"), never 0.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

GRADE_POINTS: dict[str, Decimal] = {
    "A": Decimal("4.00"),
    "A-": Decimal("3.67"),
    "B+": Decimal("3.33"),
    "B": Decimal("3.00"),
    "B-": Decimal("2.67"),
    "C+": Decimal("2.33"),
    "C": Decimal("2.00"),
    "C-": Decimal("1.67"),
    "D+": Decimal("1.33"),
    "D": Decimal("1.00"),
    "F": Decimal("0.00"),
}
LETTERS: tuple[str, ...] = tuple(GRADE_POINTS)
FAILING = frozenset({"F"})

SEASONS: tuple[str, ...] = ("spring", "summer", "fall")   # order inside a calendar year
DEGREES: tuple[str, ...] = ("bachelor", "master", "doctorate")
ACADEMIC_STATUSES: tuple[str, ...] = ("active", "leave", "graduated")
GRADE_SOURCES: tuple[str, ...] = ("teacher", "demo")


def points(letter: str) -> Decimal:
    try:
        return GRADE_POINTS[letter]
    except KeyError:
        raise ValueError(f"unknown grade {letter!r}") from None


def is_passing(letter: str) -> bool:
    points(letter)  # validates
    return letter not in FAILING


def round_gpa(value: Decimal) -> float:
    return float(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


@dataclass(frozen=True)
class Graded:
    """One graded course as far as GPA is concerned."""

    letter: str
    credits: int


@dataclass(frozen=True)
class GpaResult:
    gpa: float | None
    graded_credits: int     # all graded courses (GPA weight)
    earned_credits: int     # passing grades only
    courses: int
    failed: int


def compute_gpa(items: Iterable[Graded]) -> GpaResult:
    weighted = Decimal("0")
    graded = earned = courses = failed = 0
    for item in items:
        if item.credits <= 0:
            raise ValueError("credits must be positive")
        weighted += points(item.letter) * item.credits
        graded += item.credits
        courses += 1
        if is_passing(item.letter):
            earned += item.credits
        else:
            failed += 1
    gpa = round_gpa(weighted / graded) if graded else None
    return GpaResult(gpa=gpa, graded_credits=graded, earned_credits=earned, courses=courses, failed=failed)


def term_sort_key(year: int, season: str) -> tuple[int, int]:
    """Chronological order: Spring 2025 < Summer 2025 < Fall 2025 < Spring 2026."""
    return (year, SEASONS.index(season))


def season_for_month(month: int) -> str:
    """Which term a calendar month belongs to (used to create the current term)."""
    if not 1 <= month <= 12:
        raise ValueError("month must be 1-12")
    if month <= 5:
        return "spring"
    if month <= 7:
        return "summer"
    return "fall"


def progress_percent(earned: int, required: int | None) -> float | None:
    if not required:
        return None
    return round(min(100.0, earned * 100 / required), 1)
