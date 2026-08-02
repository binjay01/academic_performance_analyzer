from pathlib import Path
from src.parser import parse_transcript_pdf
from src.analyzer import build_analysis

files = [
    Path(r"c:\Users\user\Downloads\1H2.pdf"),
    Path(r"c:\Users\user\Downloads\1G1.pdf"),
    Path(r"c:\Users\user\Downloads\1G4 BUSINESS OPTION.pdf"),
    Path(r"c:\Users\user\Downloads\1G2 ICT OPTION.pdf"),
    Path(r"c:\Users\user\Downloads\1S1.pdf"),
]

print(f"{'Class':<22} {'N':>3} {'Avg':>5} {'Med':>5} {'Top subject':<24} {'Lowest subject':<24} {'Top student':<24} {'T/UM/LM/Lo'}")
for f in files:
    name = f.stem
    students = parse_transcript_pdf(f)
    a = build_analysis(students, name)
    o = a["overview"]
    top = o["top_subjects"][0][0] if o["top_subjects"] else "-"
    low = o["lowest_subjects"][0][0] if o["lowest_subjects"] else "-"
    b = o["band_counts"]
    bands = f"{b.get('Top Performers',0)}/{b.get('Upper-Mid Performers',0)}/{b.get('Lower-Mid Performers',0)}/{b.get('Low Performers',0)}"
    print(
        f"{name:<22} {o['students_with_data']:3} {o['cohort_average_gpa']:5.2f} "
        f"{o['median_student_gpa']:5.2f} {top:<24} {low:<24} "
        f"{o['highest_student_name'][:24]:<24} {bands}"
    )
