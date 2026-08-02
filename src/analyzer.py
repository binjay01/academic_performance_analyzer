"""Compute cohort, subject, and student performance statistics."""

from __future__ import annotations

import statistics
from collections import defaultdict
from . import config
from .grades import (
    WASSCE_GRADE_ORDER,
    format_grade_breakdown,
    gpa_to_wassce_grade,
    normalize_wassce_grade,
)
from .models import CohortMeta, StudentRecord, SubjectStats

# Grades strictly below C6 on the transcript scale
GRADES_BELOW_C6 = {"D7", "E8", "F9"}


def subjects_below_c6(student: StudentRecord) -> list:
    """Subjects with grade strictly below C6 (D7, E8, F9)."""
    weak = []
    for sub in student.subjects:
        grade = normalize_wassce_grade(sub.grade_raw, sub.gpa)
        if grade in GRADES_BELOW_C6 or sub.gpa < config.SUPPORT_SUBJECT_GPA_THRESHOLD:
            weak.append(sub)
    return weak


def students_needing_support(students: list[StudentRecord]) -> list[dict]:
    """Targeted support: students with one or more subjects graded below C6."""
    rows: list[dict] = []
    for s in sorted(students, key=lambda x: (x.average_gpa, x.name.lower())):
        weak = subjects_below_c6(s)
        if not weak:
            continue
        detail = ", ".join(f"{w.name} ({w.grade_raw})" for w in weak)
        rows.append(
            {
                "student_id": s.student_id,
                "name": s.name,
                "average_gpa": s.average_gpa,
                "band": student_band(s.average_gpa),
                "weak_count": len(weak),
                "class_name": s.class_name,
                "subjects_needing_support": ", ".join(w.name for w in weak),
                "weak_detail": detail,
                "reason": f"{len(weak)} subject(s) below C6: {detail}",
                "worst_subject": ", ".join(w.name for w in s.worst_subjects) if s.worst_subjects else "—",
                "is_critical": _is_critical(s, weak),
            }
        )
    return rows


def students_needing_critical_support(students: list[StudentRecord]) -> list[dict]:
    """
    Critical targeted support:
    - more than 4 subjects graded below C6, OR
    - CGPA < 2.0
    """
    rows: list[dict] = []
    for s in sorted(students, key=lambda x: (x.average_gpa, x.name.lower())):
        weak = subjects_below_c6(s)
        if not _is_critical(s, weak):
            continue
        reasons = []
        if len(weak) > config.CRITICAL_WEAK_SUBJECT_COUNT:
            reasons.append(
                f"{len(weak)} subjects below C6 (threshold: more than {config.CRITICAL_WEAK_SUBJECT_COUNT})"
            )
        if s.average_gpa < config.CRITICAL_CGPA_THRESHOLD:
            reasons.append(f"CGPA {s.average_gpa:.2f} < {config.CRITICAL_CGPA_THRESHOLD:.1f}")
        detail = ", ".join(f"{w.name} ({w.grade_raw})" for w in weak) if weak else "—"
        rows.append(
            {
                "student_id": s.student_id,
                "name": s.name,
                "average_gpa": s.average_gpa,
                "band": student_band(s.average_gpa),
                "weak_count": len(weak),
                "class_name": s.class_name,
                "subjects_needing_support": ", ".join(w.name for w in weak) if weak else "—",
                "weak_detail": detail,
                "reason": "; ".join(reasons),
                "worst_subject": ", ".join(w.name for w in s.worst_subjects) if s.worst_subjects else "—",
            }
        )
    return rows


def _is_critical(student: StudentRecord, weak: list | None = None) -> bool:
    if weak is None:
        weak = subjects_below_c6(student)
    return (
        len(weak) > config.CRITICAL_WEAK_SUBJECT_COUNT
        or student.average_gpa < config.CRITICAL_CGPA_THRESHOLD
    )


def infer_cohort_meta(students: list[StudentRecord], source_label: str) -> CohortMeta:
    def mode_or_blank(values: list[str]) -> str:
        cleaned = [v.strip() for v in values if v and v.strip()]
        if not cleaned:
            return ""
        return max(set(cleaned), key=cleaned.count)

    return CohortMeta(
        school_name=config.SCHOOL_NAME,
        level=mode_or_blank([s.level or s.class_name for s in students]),
        year=mode_or_blank([s.year for s in students]),
        semester=config.SEMESTER_LABEL,
        study_area=mode_or_blank([s.study_area or s.programme for s in students]),
        total_cohort=len(students),
        source_label=source_label,
    )


def student_band(gpa: float) -> str:
    if gpa >= 3.00:
        return config.BAND_TOP[0]
    if gpa >= 2.50:
        return config.BAND_UPPER_MID[0]
    if gpa >= 2.00:
        return config.BAND_LOWER_MID[0]
    return config.BAND_LOW[0]


def group_students_by_band(students: list[StudentRecord]) -> dict[str, list[StudentRecord]]:
    order = [
        config.BAND_TOP[0],
        config.BAND_UPPER_MID[0],
        config.BAND_LOWER_MID[0],
        config.BAND_LOW[0],
    ]
    groups: dict[str, list[StudentRecord]] = {name: [] for name in order}
    for s in sorted(students, key=lambda x: (-x.average_gpa, x.name.lower())):
        groups[student_band(s.average_gpa)].append(s)
    return groups


def compute_subject_stats(students: list[StudentRecord]) -> list[SubjectStats]:
    by_subject_gpa: dict[str, list[float]] = defaultdict(list)
    by_subject_grades: dict[str, list[str]] = defaultdict(list)
    for s in students:
        for sub in s.subjects:
            by_subject_gpa[sub.name].append(sub.gpa)
            by_subject_grades[sub.name].append(normalize_wassce_grade(sub.grade_raw, sub.gpa))

    stats: list[SubjectStats] = []
    for name, values in sorted(by_subject_gpa.items(), key=lambda kv: (-statistics.mean(kv[1]), kv[0])):
        mean = statistics.mean(values)
        median = statistics.median(values)
        stdev = statistics.pstdev(values) if len(values) > 1 else 0.0
        pass_rate = 100.0 * sum(1 for v in values if v >= 2.0) / len(values)
        distinction = 100.0 * sum(1 for v in values if v >= 3.5) / len(values)
        mean_rounded = round(mean, 2)
        insight = _subject_insight(name, mean, pass_rate, distinction, stdev, len(values))
        grade_counts = {g: 0 for g in WASSCE_GRADE_ORDER}
        for g in by_subject_grades[name]:
            if g in grade_counts:
                grade_counts[g] += 1
            else:
                grade_counts[g] = grade_counts.get(g, 0) + 1
        stats.append(
            SubjectStats(
                name=name,
                mean_gpa=mean_rounded,
                median_gpa=round(median, 2),
                min_gpa=round(min(values), 2),
                max_gpa=round(max(values), 2),
                stdev_gpa=round(stdev, 2),
                count=len(values),
                pass_rate=round(pass_rate, 1),
                distinction_rate=round(distinction, 1),
                equivalent_grade=gpa_to_wassce_grade(mean_rounded),
                grade_counts=grade_counts,
                grade_breakdown=format_grade_breakdown(grade_counts),
                insight=insight,
            )
        )
    return stats


def _subject_insight(
    name: str,
    mean: float,
    pass_rate: float,
    distinction: float,
    stdev: float,
    n: int,
) -> str:
    parts: list[str] = []
    if mean >= 3.2:
        parts.append(f"{name} is a cohort strength with a strong mean GPA of {mean:.2f}.")
    elif mean >= 2.5:
        parts.append(f"{name} shows solid mid-range performance (mean GPA {mean:.2f}).")
    elif mean >= 2.0:
        parts.append(f"{name} is borderline; mean GPA {mean:.2f} suggests uneven mastery.")
    else:
        parts.append(f"{name} is a priority concern with mean GPA {mean:.2f}.")

    if pass_rate >= 90:
        parts.append(f"Pass rate is excellent at {pass_rate:.0f}%.")
    elif pass_rate < 70:
        parts.append(f"Pass rate of {pass_rate:.0f}% indicates a significant share of students below competency.")

    if distinction >= 25:
        parts.append(f"High distinction share ({distinction:.0f}%) shows a capable top tier.")
    if stdev >= 1.0:
        parts.append("Wide score dispersion points to mixed readiness — differentiated instruction recommended.")
    if n < 5:
        parts.append("Small sample — interpret cautiously.")
    return " ".join(parts)


def overview_metrics(students: list[StudentRecord], subject_stats: list[SubjectStats]) -> dict:
    valid = [s for s in students if s.subjects]
    gpas = [s.average_gpa for s in valid]
    top_subjects = []
    lowest_subjects = []
    if subject_stats:
        best_mean = subject_stats[0].mean_gpa
        top_subjects = [s for s in subject_stats if s.mean_gpa == best_mean]
        worst_mean = subject_stats[-1].mean_gpa
        lowest_subjects = [s for s in subject_stats if s.mean_gpa == worst_mean]

    highest_student = max(valid, key=lambda s: s.average_gpa) if valid else None
    lowest_student = min(valid, key=lambda s: s.average_gpa) if valid else None
    cohort_avg = round(statistics.mean(gpas), 2) if gpas else 0.0

    bands = group_students_by_band(valid)
    return {
        "total_students": len(students),
        "students_with_data": len(valid),
        "cohort_average_gpa": cohort_avg,
        "median_student_gpa": round(statistics.median(gpas), 2) if gpas else 0.0,
        "highest_student_gpa": highest_student.average_gpa if highest_student else 0.0,
        "highest_student_name": highest_student.name if highest_student else "—",
        "highest_student_id": highest_student.student_id if highest_student else "—",
        "lowest_student_gpa": lowest_student.average_gpa if lowest_student else 0.0,
        "lowest_student_name": lowest_student.name if lowest_student else "—",
        "lowest_student_id": lowest_student.student_id if lowest_student else "—",
        "top_subjects": [(s.name, s.mean_gpa) for s in top_subjects],
        "lowest_subjects": [(s.name, s.mean_gpa) for s in lowest_subjects],
        "band_counts": {k: len(v) for k, v in bands.items()},
        "support_count": len(students_needing_support(valid)),
        "critical_support_count": len(students_needing_critical_support(valid)),
        "subject_count": len(subject_stats),
    }


def key_observations(students: list[StudentRecord], subject_stats: list[SubjectStats], overview: dict) -> list[str]:
    notes: list[str] = []
    notes.append(
        f"Cohort mean GPA is {overview['cohort_average_gpa']:.2f} across "
        f"{overview['students_with_data']} students with Semester 1 results."
    )
    if overview["top_subjects"]:
        names = ", ".join(f"{n} ({g:.2f})" for n, g in overview["top_subjects"])
        notes.append(f"Strongest subject performance: {names}.")
    if overview["lowest_subjects"]:
        names = ", ".join(f"{n} ({g:.2f})" for n, g in overview["lowest_subjects"])
        notes.append(f"Weakest subject performance: {names} — prioritise remediation.")

    bands = overview["band_counts"]
    top_n = bands.get(config.BAND_TOP[0], 0)
    low_n = bands.get(config.BAND_LOW[0], 0)
    total = max(overview["students_with_data"], 1)
    notes.append(
        f"{top_n} student(s) ({100 * top_n / total:.0f}%) are Top Performers (GPA >= 3.00); "
        f"{low_n} ({100 * low_n / total:.0f}%) fall in the Low Performers band (GPA < 2.0)."
    )
    notes.append(
        f"{overview['support_count']} student(s) require targeted academic support "
        f"(one or more subjects graded below C6)."
    )
    notes.append(
        f"{overview['critical_support_count']} student(s) are on critical targeted support "
        f"(more than {config.CRITICAL_WEAK_SUBJECT_COUNT} subjects below C6 and/or CGPA < {config.CRITICAL_CGPA_THRESHOLD:.1f})."
    )

    volatile = [s for s in subject_stats if s.stdev_gpa >= 1.0]
    if volatile:
        notes.append(
            "High within-subject variance in: "
            + ", ".join(s.name for s in volatile[:5])
            + " — consider streaming or scaffolded support."
        )
    return notes


def strategic_recommendations(
    students: list[StudentRecord],
    subject_stats: list[SubjectStats],
    overview: dict,
) -> list[dict]:
    """Actionable recommendations for school leadership."""
    recs: list[dict] = []
    weak_subjects = [s for s in subject_stats if s.mean_gpa < 2.4]
    strong_subjects = [s for s in subject_stats if s.mean_gpa >= 3.0]
    support = students_needing_support(students)
    critical = students_needing_critical_support(students)

    if weak_subjects:
        recs.append(
            {
                "priority": "High",
                "theme": "Subject remediation",
                "recommendation": (
                    "Launch structured remediation (after-school clinics / peer tutoring) for: "
                    + ", ".join(s.name for s in weak_subjects)
                    + "."
                ),
                "rationale": "These subjects post mean GPAs below 2.40 and drag cohort outcomes.",
            }
        )
    if critical:
        recs.append(
            {
                "priority": "High",
                "theme": "Critical targeted support",
                "recommendation": (
                    f"Escalate intensive intervention for the {len(critical)} critically flagged student(s): "
                    "timetabled remediation, weekly HOD review, and parent conference within two weeks."
                ),
                "rationale": (
                    f"Critical criteria: more than {config.CRITICAL_WEAK_SUBJECT_COUNT} subjects below C6 "
                    f"and/or CGPA < {config.CRITICAL_CGPA_THRESHOLD:.1f}."
                ),
            }
        )
    if support:
        recs.append(
            {
                "priority": "High",
                "theme": "Targeted student support",
                "recommendation": (
                    f"Assign academic mentors to the {len(support)} student(s) with subject(s) below C6; "
                    "agree Individual Learning Plans with subject teachers and parents."
                ),
                "rationale": "Grades below C6 (D7/E8/F9) signal risk of failure without early subject-level support.",
            }
        )
    if strong_subjects:
        recs.append(
            {
                "priority": "Medium",
                "theme": "Leverage strengths",
                "recommendation": (
                    "Document and share instructional practices from high-performing subjects: "
                    + ", ".join(s.name for s in strong_subjects[:4])
                    + "."
                ),
                "rationale": "Peer-teacher learning spreads what already works in this cohort.",
            }
        )

    low_band = overview["band_counts"].get(config.BAND_LOW[0], 0)
    total = max(overview["students_with_data"], 1)
    if low_band / total >= 0.2:
        recs.append(
            {
                "priority": "High",
                "theme": "Cohort risk",
                "recommendation": (
                    "Convene a Semester 1 performance review with HODs; set mid-Semester 2 "
                    "checkpoints for all Low Performers."
                ),
                "rationale": f"{100 * low_band / total:.0f}% of the cohort is below GPA 2.0.",
            }
        )
    else:
        recs.append(
            {
                "priority": "Medium",
                "theme": "Sustain momentum",
                "recommendation": (
                    "Maintain enrichment pathways for Top Performers (GPA >= 3.00) while "
                    "keeping light-touch monitoring on Upper-Mid students near the 3.00 threshold."
                ),
                "rationale": "Protect the upper tail and prevent mid-band slippage.",
            }
        )

    recs.append(
        {
            "priority": "Medium",
            "theme": "Assessment & feedback",
            "recommendation": (
                "Standardise formative checks (fortnightly mini-assessments) in the weakest "
                "two subjects and feed results into class-level dashboards."
            ),
            "rationale": "Frequent, low-stakes data improves responsiveness before end-of-term exams.",
        }
    )
    recs.append(
        {
            "priority": "Low",
            "theme": "Parental engagement",
            "recommendation": (
                "Issue concise Semester 1 progress notes to parents of students on the "
                "targeted-support list, with concrete home-study actions."
            ),
            "rationale": "Home–school alignment multiplies the effect of school-based interventions.",
        }
    )
    return recs


def build_analysis(
    students: list[StudentRecord],
    source_label: str,
    *,
    study_area: str | None = None,
    preserve_student_class: bool = False,
) -> dict:
    """Full analysis payload consumed by Excel / PDF writers."""
    if not preserve_student_class:
        # Single-class reports: class follows the uploaded filename
        for s in students:
            s.class_name = source_label
    meta = infer_cohort_meta(students, source_label)
    if study_area is not None:
        meta.study_area = study_area
    subject_stats = compute_subject_stats(students)
    overview = overview_metrics(students, subject_stats)
    bands = group_students_by_band([s for s in students if s.subjects])
    support = students_needing_support([s for s in students if s.subjects])
    critical_support = students_needing_critical_support([s for s in students if s.subjects])
    observations = key_observations(students, subject_stats, overview)
    recommendations = strategic_recommendations(students, subject_stats, overview)
    return {
        "meta": meta,
        "students": students,
        "subject_stats": subject_stats,
        "overview": overview,
        "bands": bands,
        "support": support,
        "critical_support": critical_support,
        "observations": observations,
        "recommendations": recommendations,
        "show_student_class": preserve_student_class,
    }
