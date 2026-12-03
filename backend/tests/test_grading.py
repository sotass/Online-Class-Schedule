"""GPA rules (pure Python - runs without FastAPI/SQLAlchemy)."""

from decimal import Decimal

import pytest

from app.grading import (
    GRADE_POINTS,
    Graded,
    compute_gpa,
    is_passing,
    points,
    progress_percent,
    season_for_month,
    term_sort_key,
)


def test_scale_is_the_4_0_scale():
    assert list(GRADE_POINTS) == ["A", "A-", "B+", "B", "B-", "C+", "C", "C-", "D+", "D", "F"]
    assert points("A") == Decimal("4.00") and points("B+") == Decimal("3.33") and points("F") == 0
    # strictly decreasing
    values = list(GRADE_POINTS.values())
    assert values == sorted(values, reverse=True) and len(set(values)) == len(values)


def test_unknown_grade_is_rejected():
    with pytest.raises(ValueError):
        points("A+")
    with pytest.raises(ValueError):
        compute_gpa([Graded("E", 3)])


def test_no_grades_means_no_gpa_not_zero():
    result = compute_gpa([])
    assert result.gpa is None
    assert (result.graded_credits, result.earned_credits, result.courses, result.failed) == (0, 0, 0, 0)


def test_gpa_is_weighted_by_credits():
    # (4.00*5 + 3.00*3) / 8 = 3.625 -> 3.63 (half up)
    result = compute_gpa([Graded("A", 5), Graded("B", 3)])
    assert result.gpa == 3.63
    assert result.graded_credits == 8 and result.earned_credits == 8


def test_f_counts_in_gpa_but_earns_no_credits():
    result = compute_gpa([Graded("A", 4), Graded("F", 4)])
    assert result.gpa == 2.0
    assert result.graded_credits == 8 and result.earned_credits == 4
    assert result.failed == 1 and not is_passing("F") and is_passing("D")


def test_rounding_is_half_up():
    # (3.67*1 + 3.33*1) / 2 = 3.50 exactly; (3.33 + 3.00 + 3.00) / 3 = 3.11
    assert compute_gpa([Graded("A-", 1), Graded("B+", 1)]).gpa == 3.5
    assert compute_gpa([Graded("B+", 1), Graded("B", 1), Graded("B", 1)]).gpa == 3.11
    # (4.00 + 2.67) / 2 = 3.335 exactly -> 3.34 (binary floats would round it down to 3.33)
    assert compute_gpa([Graded("A", 1), Graded("B-", 1)]).gpa == 3.34
    assert round(3.335, 2) == 3.33   # the float trap the Decimal code avoids


def test_zero_credits_are_rejected():
    with pytest.raises(ValueError):
        compute_gpa([Graded("A", 0)])


def test_terms_sort_chronologically():
    terms = [(2026, "spring"), (2025, "fall"), (2025, "spring"), (2025, "summer")]
    assert sorted(terms, key=lambda t: term_sort_key(*t)) == [
        (2025, "spring"), (2025, "summer"), (2025, "fall"), (2026, "spring")]


@pytest.mark.parametrize("month, season", [(1, "spring"), (5, "spring"), (6, "summer"), (7, "summer"),
                                           (8, "fall"), (11, "fall"), (12, "fall")])
def test_season_for_month(month, season):
    assert season_for_month(month) == season


def test_progress_percent():
    assert progress_percent(65, 130) == 50.0
    assert progress_percent(200, 130) == 100.0
    assert progress_percent(10, None) is None


# Independent expectation, copied from the frontend-e2e.js test of the old demo:
#   pts += GP[g]*c; cr += c; if (g !== 'F') earned += c;  gpa = (pts/cr).toFixed(2)
E2E_GP = {"A": 4, "A-": 3.67, "B+": 3.33, "B": 3, "B-": 2.67, "C+": 2.33, "C": 2, "C-": 1.67,
          "D+": 1.33, "D": 1, "F": 0}
E2E_CRED = [[5, 3, 3, 5, 2], [5, 5, 3, 3, 2], [5, 4, 4, 3, 2], [4, 3, 3, 5, 3], [5, 4, 4, 4, 3], [5, 5, 3, 4, 3]]


def e2e_expectation(rows):
    pts = cr = earned = 0
    for i, row in enumerate(rows):
        for k, g in enumerate(row):
            c = E2E_CRED[i][k]
            pts += E2E_GP[g] * c
            cr += c
            if g != "F":
                earned += c
    return (round(pts / cr + 1e-9, 2) if cr else None), earned


def test_demo_transcripts_match_the_independent_frontend_formula():
    pytest.importorskip("sqlalchemy")   # the demo data lives in a module that imports the ORM
    from app.seed_demo_academic import CURRICULUM, DEMO_ACADEMIC

    # the curriculum credits are the same table the old e2e test used
    assert [[c["credits"] for c in sem] for sem in CURRICULUM] == E2E_CRED
    for email, (_spec, _admission, _year, rows) in DEMO_ACADEMIC.items():
        result = compute_gpa(Graded(letter, CURRICULUM[i][k]["credits"])
                             for i, row in enumerate(rows) for k, letter in enumerate(row))
        gpa, earned = e2e_expectation(rows)
        assert (result.gpa, result.earned_credits) == (gpa, earned), email
    # the value the old demo comment claimed for student@kbtu.kz ("GPA 3.54, checked by hand")
    assert compute_gpa(Graded(letter, CURRICULUM[i][k]["credits"])
                       for i, row in enumerate(DEMO_ACADEMIC["student@kbtu.kz"][3])
                       for k, letter in enumerate(row)).gpa == 3.54
