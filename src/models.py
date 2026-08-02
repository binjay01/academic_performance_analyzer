"""Data models for transcript analysis."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class SubjectResult:
    name: str
    grade_raw: str
    gpa: float
    credits: float = 1.0


@dataclass
class StudentRecord:
    student_id: str
    name: str
    programme: str = ""
    class_name: str = ""
    level: str = ""
    year: str = ""
    study_area: str = ""
    source_file: str = ""
    credits_earned: Optional[float] = None
    subjects: list[SubjectResult] = field(default_factory=list)

    @property
    def total_gpa_points(self) -> float:
        return sum(s.gpa * s.credits for s in self.subjects)

    @property
    def total_credits(self) -> float:
        return sum(s.credits for s in self.subjects) or 1.0

    @property
    def display_credits(self) -> float:
        """Credits Earned from transcript when available, else sum of subject credits."""
        if self.credits_earned is not None:
            return self.credits_earned
        return round(sum(s.credits for s in self.subjects), 1)

    @property
    def average_gpa(self) -> float:
        if not self.subjects:
            return 0.0
        return round(self.total_gpa_points / self.total_credits, 2)

    @property
    def best_subjects(self) -> list[SubjectResult]:
        if not self.subjects:
            return []
        best_gpa = max(s.gpa for s in self.subjects)
        return [s for s in self.subjects if s.gpa == best_gpa]

    @property
    def worst_subjects(self) -> list[SubjectResult]:
        if not self.subjects:
            return []
        worst_gpa = min(s.gpa for s in self.subjects)
        # If every subject shares the same GPA, treat all as best only
        best_gpa = max(s.gpa for s in self.subjects)
        if worst_gpa == best_gpa:
            return []
        return [s for s in self.subjects if s.gpa == worst_gpa]

    @property
    def best_subject(self) -> Optional[SubjectResult]:
        best = self.best_subjects
        return best[0] if best else None

    @property
    def worst_subject(self) -> Optional[SubjectResult]:
        worst = self.worst_subjects
        return worst[0] if worst else None

    def weak_subjects(self, threshold: float = 2.0) -> list[SubjectResult]:
        return [s for s in self.subjects if s.gpa < threshold]


@dataclass
class SubjectStats:
    name: str
    mean_gpa: float
    median_gpa: float
    min_gpa: float
    max_gpa: float
    stdev_gpa: float
    count: int
    pass_rate: float  # % with GPA >= 2.0
    distinction_rate: float  # % with GPA >= 3.5
    equivalent_grade: str = ""  # WASSCE grade nearest to mean GPA (A1–F9)
    grade_counts: dict[str, int] = field(default_factory=dict)  # e.g. {"A1": 4, "B3": 5}
    grade_breakdown: str = ""  # "A1 - 4, B3 - 5, ..."
    insight: str = ""


@dataclass
class CohortMeta:
    school_name: str
    level: str = ""
    year: str = ""
    semester: str = "Semester 1"
    study_area: str = ""
    total_cohort: int = 0
    source_label: str = ""
