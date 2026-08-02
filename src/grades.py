"""Grade-to-GPA mappings for Ghanaian SHS continuous assessment / semester transcripts."""

from __future__ import annotations

import re
from typing import Optional

# Letter grades on a 4.0 scale (common SHS / university-prep mapping)
LETTER_TO_GPA: dict[str, float] = {
    "A+": 4.0,
    "A": 4.0,
    "A-": 3.7,
    "B+": 3.5,
    "B": 3.0,
    "B-": 2.7,
    "C+": 2.5,
    "C": 2.0,
    "C-": 1.7,
    "D+": 1.5,
    "D": 1.0,
    "D-": 0.7,
    "E": 0.5,
    "F": 0.0,
    "F9": 0.0,
}

# WASSCE-style numeric grades (1 best → 9 worst) mapped to 4.0 GPA
NUMERIC_WASCE_TO_GPA: dict[int, float] = {
    1: 4.0,  # A1
    2: 3.5,  # B2
    3: 3.0,  # B3
    4: 2.5,  # C4
    5: 2.0,  # C5
    6: 1.5,  # C6
    7: 1.0,  # D7
    8: 0.5,  # E8
    9: 0.0,  # F9
}

# Percentage bands → GPA (when transcripts report raw scores)
PERCENT_BANDS: list[tuple[float, float, float, str]] = [
    # (min_inclusive, max_inclusive, gpa, letter)
    (80, 100, 4.0, "A"),
    (75, 79.99, 3.5, "B+"),
    (70, 74.99, 3.0, "B"),
    (65, 69.99, 2.5, "C+"),
    (60, 64.99, 2.0, "C"),
    (55, 59.99, 1.5, "D+"),
    (50, 54.99, 1.0, "D"),
    (40, 49.99, 0.5, "E"),
    (0, 39.99, 0.0, "F"),
]


def normalize_grade_token(raw: str) -> str:
    """Strip whitespace and normalise common grade spellings."""
    token = re.sub(r"\s+", "", str(raw).strip().upper())
    token = token.replace("GRADE", "")
    return token


def grade_to_gpa(raw: str | float | int | None) -> Optional[float]:
    """
    Convert a grade token to a 4.0-scale GPA.

    Accepts letter grades (A, B+, …), WASSCE numbers (1–9),
    percentages (0–100), or an already-numeric GPA (0–4).
    """
    if raw is None:
        return None

    if isinstance(raw, (int, float)):
        value = float(raw)
        if 0 <= value <= 4.0:
            # Ambiguous: treat values ≤ 4 as GPA if clearly on that scale,
            # unless they are integers 1–9 (WASSCE).
            if isinstance(raw, int) and 1 <= raw <= 9:
                return NUMERIC_WASCE_TO_GPA.get(raw)
            return round(value, 2)
        if 0 <= value <= 100:
            return _percent_to_gpa(value)
        return None

    token = normalize_grade_token(str(raw))
    if not token or token in {"N/A", "NA", "-", "—", "NIL", "ABS", "IC"}:
        return None

    if token in LETTER_TO_GPA:
        return LETTER_TO_GPA[token]

    # A1 / B2 / C4 style
    m = re.fullmatch(r"([A-F])([1-9])", token)
    if m:
        return NUMERIC_WASCE_TO_GPA.get(int(m.group(2)))

    # Pure numeric string
    try:
        num = float(token)
    except ValueError:
        return None

    if num.is_integer() and 1 <= int(num) <= 9:
        return NUMERIC_WASCE_TO_GPA.get(int(num))
    if 0 <= num <= 4.0:
        return round(num, 2)
    if 0 <= num <= 100:
        return _percent_to_gpa(num)
    return None


def _percent_to_gpa(score: float) -> float:
    for lo, hi, gpa, _ in PERCENT_BANDS:
        if lo <= score <= hi:
            return gpa
    return 0.0


def gpa_to_letter(gpa: float) -> str:
    """Best-effort letter label for a GPA value."""
    if gpa >= 3.7:
        return "A"
    if gpa >= 3.5:
        return "B+"
    if gpa >= 3.0:
        return "B"
    if gpa >= 2.5:
        return "C+"
    if gpa >= 2.0:
        return "C"
    if gpa >= 1.5:
        return "D+"
    if gpa >= 1.0:
        return "D"
    if gpa >= 0.5:
        return "E"
    return "F"


# MEDASSHS / WASSCE grade-point ladder (from official transcript key)
GPA_TO_WASSCE: list[tuple[float, str]] = [
    (4.0, "A1"),
    (3.5, "B2"),
    (3.0, "B3"),
    (2.5, "C4"),
    (2.0, "C5"),
    (1.5, "C6"),
    (1.0, "D7"),
    (0.5, "E8"),
    (0.0, "F9"),
]


def gpa_to_wassce_grade(gpa: float) -> str:
    """
    Map a GPA (including subject mean GPA) to the nearest equivalent
    transcript grade: A1, B2, B3, C4, C5, C6, D7, E8, F9.
    """
    if gpa is None:
        return "—"
    value = max(0.0, min(4.0, float(gpa)))
    best_grade = "F9"
    best_dist = abs(value - 0.0)
    for point, grade in GPA_TO_WASSCE:
        dist = abs(value - point)
        if dist < best_dist - 1e-9:
            best_dist = dist
            best_grade = grade
    return best_grade


WASSCE_GRADE_ORDER = ["A1", "B2", "B3", "C4", "C5", "C6", "D7", "E8", "F9"]


def normalize_wassce_grade(raw: str | float | int | None, gpa: float | None = None) -> str:
    """Normalise a transcript grade token to A1–F9 for counting."""
    if raw is not None:
        token = normalize_grade_token(str(raw))
        if token in WASSCE_GRADE_ORDER:
            return token
        m = re.fullmatch(r"([A-F])([1-9])", token)
        if m:
            mapped = {
                "1": "A1", "2": "B2", "3": "B3", "4": "C4", "5": "C5",
                "6": "C6", "7": "D7", "8": "E8", "9": "F9",
            }
            return mapped.get(m.group(2), gpa_to_wassce_grade(gpa if gpa is not None else 0.0))
    if gpa is not None:
        return gpa_to_wassce_grade(gpa)
    return "F9"


def format_grade_breakdown(counts: dict[str, int]) -> str:
    """Format counts as 'A1 - 4, B3 - 5' (grades with zero omitted)."""
    parts = [f"{g} - {counts[g]}" for g in WASSCE_GRADE_ORDER if counts.get(g, 0) > 0]
    return ", ".join(parts) if parts else "—"


def format_gpa(value: Optional[float], digits: int = 2) -> str:
    if value is None:
        return "—"
    return f"{value:.{digits}f}"
