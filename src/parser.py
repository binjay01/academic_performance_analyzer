"""Extract Semester 1 subject results from student transcript PDFs.

Supports Tema Methodist Day SHS official transcript packs where each student
occupies one page (with an alternating grade-key page), using the layout:

    Course Title | Sem1 GPA | Sem1 Final Grade | Sem2 GPA | Sem2 Final Grade
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable, Optional

import pdfplumber

from .grades import grade_to_gpa
from .models import StudentRecord, SubjectResult

SCHOOL_PREFIX = re.compile(
    r"(?i)^TEMA\s+METHODIST\s+DAY\s+SENIOR\s+HIGH\s*(?:SCHOOL)?\s*"
)
GRADE_KEY_MARKER = re.compile(r"(?i)GRADE\s+INTERPRETATION")
TRANSCRIPT_MARKER = re.compile(r"(?i)OFFICIAL\s+TRANSCRIPT|Year\s+\d+\s+Academic\s+Record")

REF_ID_RE = re.compile(r"(?i)Ass(?:'|’)?t\s*Ref\s*ID\s*:\s*([A-Za-z0-9]+)")
STUDY_AREA_RE = re.compile(
    r"(?i)Study\s*Area\s*:\s*(.+?)(?=Date of Birth|Year of Admission|P\.O|Tel\.|Ass(?:'|’)?t\s*Ref)",
    re.DOTALL,
)
YEAR_ADM_RE = re.compile(r"(?i)Year of Admission\s*:\s*(\d{4})")
YEAR_RECORD_RE = re.compile(r"(?i)\b(Year\s+[123])\s+Academic\s+Record")
CUM_GPA_RE = re.compile(r"(?i)Cumulative\s+GPA\s*:\s*([0-9.]+)")
CREDITS_EARNED_RE = re.compile(r"(?i)Credits\s+Earned\s*:\s*([0-9.]+)")

# Generic fallbacks (single-student / alternate layouts)
NAME_PATTERNS = [
    re.compile(r"(?i)(?:student\s*name|name\s*of\s*student|full\s*name)\s*[:\-]\s*(.+)"),
]
ID_PATTERNS = [
    re.compile(
        r"(?i)(?:student\s*(?:id|no|number)|index\s*(?:no|number)|admission\s*(?:no|number))"
        r"\s*[:\-]\s*([A-Za-z0-9\-/]+)"
    ),
]

SKIP_SUBJECT_NAMES = {
    "subject", "subjects", "course", "courses", "course title", "code", "credit",
    "credits", "grade", "gpa", "score", "marks", "total", "average", "remark",
    "remarks", "semester", "term", "s/n", "sn", "no", "no.", "#", "final grade",
    "year 1 academic record", "year 2 academic record", "year 3 academic record",
}


def _clean_cell(value: Optional[str]) -> str:
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value).replace("\n", " ")).strip()


def _title_case_name(name: str) -> str:
    name = re.sub(r"\s+", " ", name).strip()
    name = re.sub(r"\s*\(Photo\)\s*", " ", name, flags=re.IGNORECASE).strip()
    if not name:
        return name
    # Keep all-caps tokens readable
    return " ".join(p.capitalize() if p.isupper() and len(p) > 1 else p for p in name.split())


def _extract_medasshs_name(text: str) -> str:
    """Name is printed on the header line after the school title."""
    first = (text.splitlines() or [""])[0]
    m = SCHOOL_PREFIX.match(first)
    if m:
        return _title_case_name(first[m.end() :])
    # Sometimes SCHOOL wraps to next line: HIGH\nSCHOOL NAME...
    joined = " ".join(text.splitlines()[:3])
    m = re.search(
        r"(?i)TEMA\s+METHODIST\s+DAY\s+SENIOR\s+HIGH(?:\s+SCHOOL)?\s+([A-Z][A-Z\s'''().-]{2,60})",
        joined,
    )
    if m:
        candidate = m.group(1)
        # Stop at Study Area / SCHOOL leftovers
        candidate = re.split(r"(?i)\bSTUDY\b|\bSCHOOL\b", candidate)[0]
        return _title_case_name(candidate)
    return ""


def _extract_study_area(text: str) -> str:
    m = STUDY_AREA_RE.search(text)
    if not m:
        return ""
    area = re.sub(r"\s+", " ", m.group(1)).strip(" :")
    return area


def _is_grade_key_page(text: str) -> bool:
    return bool(GRADE_KEY_MARKER.search(text))


def _is_transcript_page(text: str, tables: list) -> bool:
    if _is_grade_key_page(text):
        return False
    if TRANSCRIPT_MARKER.search(text):
        return True
    # Table shaped like course + sem1 + sem2
    for table in tables:
        if table and len(table) >= 4 and len(table[0] or []) >= 3:
            header = " ".join(_clean_cell(c).lower() for c in (table[0] or []) + (table[1] or []))
            if "course" in header and "semester" in header:
                return True
    return False


def _subjects_from_medasshs_table(table: list[list[Optional[str]]]) -> list[SubjectResult]:
    """
    Parse MEDASSHS academic record table.

    Expected columns after header rows:
      0 Course Title | 1 Sem1 GPA | 2 Sem1 Final Grade | 3 Sem2 GPA | 4 Sem2 Final Grade
    """
    subjects: list[SubjectResult] = []
    seen: set[str] = set()

    for row in table:
        if not row:
            continue
        cells = [_clean_cell(c) for c in row]
        name = cells[0] if cells else ""
        if not name or name.lower() in SKIP_SUBJECT_NAMES:
            continue
        if re.search(r"(?i)semester|final grade|^gpa$|academic record|course title", name):
            continue
        if not re.search(r"[A-Za-z]", name):
            continue

        sem1_gpa_raw = cells[1] if len(cells) > 1 else ""
        sem1_grade = cells[2] if len(cells) > 2 else ""

        # Prefer explicit Semester 1 GPA column (already on 4.0 scale)
        gpa: Optional[float] = None
        try:
            if sem1_gpa_raw not in {"", "-", "—"}:
                gpa = float(sem1_gpa_raw)
        except ValueError:
            gpa = None

        if gpa is None and sem1_grade:
            gpa = grade_to_gpa(sem1_grade)
        if gpa is None:
            continue

        # Display grade: prefer Final Grade letter (A1/B3/F9); fall back to GPA
        grade_raw = sem1_grade if sem1_grade and sem1_grade not in {"-", "—"} else sem1_gpa_raw
        key = name.lower()
        if key in seen:
            continue
        seen.add(key)
        subjects.append(SubjectResult(name=name, grade_raw=grade_raw, gpa=round(gpa, 2)))
    return subjects


def _subjects_from_text_lines(text: str) -> list[SubjectResult]:
    """
    Fallback for line layout:
      Subject  3.0  B3  0.0  -
    Only Semester 1 GPA + grade are kept.
    """
    subjects: list[SubjectResult] = []
    seen: set[str] = set()
    row_re = re.compile(
        r"^(?P<name>[A-Za-z][A-Za-z0-9 &\-/'().]+?)\s+"
        r"(?P<gpa>\d+(?:\.\d+)?)\s+"
        r"(?P<grade>A1|B2|B3|C4|C5|C6|D7|E8|F9|-)\s+"
        r"(?P<s2gpa>\d+(?:\.\d+)?)\s+"
        r"(?P<s2grade>A1|B2|B3|C4|C5|C6|D7|E8|F9|-)\s*$",
        re.IGNORECASE,
    )
    # Physical Education may wrap; stitch with next line if needed is handled by table path.
    for line in text.splitlines():
        line = re.sub(r"\s+", " ", line).strip()
        m = row_re.match(line)
        if not m:
            continue
        name = m.group("name").strip()
        if name.lower() in SKIP_SUBJECT_NAMES or "semester" in name.lower():
            continue
        gpa = float(m.group("gpa"))
        grade = m.group("grade")
        key = name.lower()
        if key in seen:
            continue
        seen.add(key)
        subjects.append(
            SubjectResult(
                name=name,
                grade_raw=grade if grade != "-" else str(gpa),
                gpa=round(gpa, 2),
            )
        )
    return subjects


def parse_transcript_page(
    text: str,
    tables: list[list[list[Optional[str]]]],
    source_file: str,
    page_no: int,
) -> Optional[StudentRecord]:
    """Parse one student transcript page into a StudentRecord (Semester 1 only)."""
    if not _is_transcript_page(text, tables):
        return None

    name = _extract_medasshs_name(text)
    student_id = ""
    m_id = REF_ID_RE.search(text)
    if m_id:
        student_id = m_id.group(1)
    study_area = _extract_study_area(text)
    year_adm = ""
    m_yr = YEAR_ADM_RE.search(text)
    if m_yr:
        year_adm = m_yr.group(1)
    level = ""
    m_lvl = YEAR_RECORD_RE.search(text)
    if m_lvl:
        level = m_lvl.group(1)

    subjects: list[SubjectResult] = []
    for table in tables:
        found = _subjects_from_medasshs_table(table)
        if len(found) > len(subjects):
            subjects = found
    if len(subjects) < 2:
        text_subjects = _subjects_from_text_lines(text)
        if len(text_subjects) > len(subjects):
            subjects = text_subjects

    if not name:
        for pat in NAME_PATTERNS:
            m = pat.search(text)
            if m:
                name = _title_case_name(m.group(1))
                break
    if not student_id:
        for pat in ID_PATTERNS:
            m = pat.search(text)
            if m:
                student_id = m.group(1)
                break
    if not name:
        name = f"Student page {page_no}"
    if not student_id:
        student_id = f"page-{page_no}"

    credits_earned = None
    m_cred = CREDITS_EARNED_RE.search(text)
    if m_cred:
        try:
            credits_earned = float(m_cred.group(1))
        except ValueError:
            credits_earned = None

    return StudentRecord(
        student_id=student_id,
        name=name,
        programme=study_area,
        class_name=study_area,
        level=level,
        year=year_adm,
        study_area=study_area,
        source_file=f"{source_file}#page{page_no}",
        credits_earned=credits_earned,
        subjects=subjects,
    )


def parse_transcript_pdf(pdf_path: Path) -> list[StudentRecord]:
    """
    Parse a transcript PDF.

    Returns a list because MEDASSHS packs contain many students in one file.
    Grade-interpretation pages are skipped. Only Semester 1 columns are used.
    """
    pdf_path = Path(pdf_path)
    records: list[StudentRecord] = []
    with pdfplumber.open(pdf_path) as pdf:
        for idx, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            if _is_grade_key_page(text):
                continue
            tables = page.extract_tables() or []
            record = parse_transcript_page(text, tables, pdf_path.name, idx)
            if record is not None:
                record.class_name = pdf_path.stem
                records.append(record)
    return records


def parse_transcript_folder(folder: Path) -> list[StudentRecord]:
    folder = Path(folder)
    pdfs = sorted({p.resolve(): p for p in list(folder.glob("*.pdf")) + list(folder.glob("*.PDF"))}.values(),
                  key=lambda p: p.name.lower())
    records: list[StudentRecord] = []
    for path in pdfs:
        try:
            records.extend(parse_transcript_pdf(path))
        except Exception as exc:  # noqa: BLE001
            records.append(
                StudentRecord(
                    student_id=path.stem,
                    name=path.stem,
                    source_file=path.name,
                    subjects=[],
                    programme=f"PARSE_ERROR: {exc}",
                )
            )
    return records


def parse_inputs(paths: Iterable[Path]) -> list[StudentRecord]:
    records: list[StudentRecord] = []
    for path in paths:
        path = Path(path)
        if path.is_dir():
            records.extend(parse_transcript_folder(path))
        elif path.suffix.lower() == ".pdf":
            records.extend(parse_transcript_pdf(path))
    return records
