"""
Generate sample Semester 1 transcript PDFs for smoke-testing the analyser.

Usage:
  py -3 tools/generate_sample_transcripts.py
"""

from __future__ import annotations

import random
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "input"

SUBJECTS = [
    "English Language",
    "Core Mathematics",
    "Integrated Science",
    "Social Studies",
    "Elective Mathematics",
    "Physics",
    "Chemistry",
    "Biology",
]

GRADES = ["A", "B+", "B", "C+", "C", "D+", "D", "E", "F"]

STUDENTS = [
    ("STM/24/001", "Ama Mensah", "General Science", "SHS 2"),
    ("STM/24/002", "Kwame Asante", "General Science", "SHS 2"),
    ("STM/24/003", "Efua Boateng", "General Science", "SHS 2"),
    ("STM/24/004", "Yaw Osei", "General Science", "SHS 2"),
    ("STM/24/005", "Abena Owusu", "General Science", "SHS 2"),
    ("STM/24/006", "Kofi Adjei", "General Science", "SHS 2"),
    ("STM/24/007", "Akosua Darko", "General Science", "SHS 2"),
    ("STM/24/008", "Nana Appiah", "General Science", "SHS 2"),
]


def write_transcript(path: Path, student_id: str, name: str, programme: str, level: str, seed: int) -> None:
    rng = random.Random(seed)
    c = canvas.Canvas(str(path), pagesize=A4)
    w, h = A4
    y = h - 2 * cm
    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(w / 2, y, "Tema Methodist Day SHS")
    y -= 18
    c.setFont("Helvetica-Bold", 12)
    c.drawCentredString(w / 2, y, "Student Academic Transcript")
    y -= 28
    c.setFont("Helvetica", 10)
    for line in (
        f"Student Name: {name}",
        f"Student ID: {student_id}",
        f"Programme: {programme}",
        f"Level: {level}",
        "Academic Year: 2025/2026",
        f"Class: {level} Science A",
    ):
        c.drawString(2 * cm, y, line)
        y -= 14

    y -= 10
    c.setFont("Helvetica-Bold", 11)
    c.drawString(2 * cm, y, "Semester 1")
    y -= 16
    c.setFont("Helvetica-Bold", 10)
    c.drawString(2 * cm, y, "Subject")
    c.drawString(11 * cm, y, "Grade")
    y -= 12
    c.setFont("Helvetica", 10)
    # Bias some students toward higher/lower performance via seed
    bias = (seed % 5) - 2
    for subject in SUBJECTS:
        idx = min(max(rng.randint(0, len(GRADES) - 1) - bias, 0), len(GRADES) - 1)
        grade = GRADES[idx]
        c.drawString(2 * cm, y, subject)
        c.drawString(11 * cm, y, grade)
        y -= 14

    y -= 16
    c.setFont("Helvetica-Bold", 11)
    c.drawString(2 * cm, y, "Semester 2")
    y -= 16
    c.setFont("Helvetica", 10)
    c.drawString(2 * cm, y, "(Results pending — ignore for this analysis)")
    for subject in SUBJECTS:
        y -= 14
        c.drawString(2 * cm, y, subject)
        c.drawString(11 * cm, y, "—")

    c.showPage()
    c.save()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for i, (sid, name, prog, level) in enumerate(STUDENTS):
        safe = name.replace(" ", "_")
        path = OUT / f"{safe}_transcript.pdf"
        write_transcript(path, sid, name, prog, level, seed=10 + i * 3)
        print(f"Wrote {path.name}")
    print(f"Done — {len(STUDENTS)} sample transcripts in {OUT}")


if __name__ == "__main__":
    main()
