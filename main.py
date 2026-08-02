#!/usr/bin/env python3
"""
Tema Methodist Day SHS — Academic Performance Analysis

Extracts Semester 1 data from student transcript PDFs, computes cohort /
subject / student statistics, and writes a professional Excel workbook
plus PDF report.

By default each PDF is analysed separately.
Output naming: <pdf_filename>_Academic_performance_analysis.xlsx / .pdf
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from src.analyzer import build_analysis
from src.excel_report import build_workbook
from src.parser import parse_inputs, parse_transcript_pdf
from src.pdf_report import build_pdf_report


def output_stem(source_label: str) -> str:
    safe = "".join(c if c.isalnum() or c in ("-", "_", " ") else "_" for c in source_label)
    safe = "_".join(safe.split())
    return f"{safe}_Academic_performance_analysis"


def collect_pdf_files(inputs: list[Path]) -> list[Path]:
    """Expand folders into individual PDF paths; keep explicit PDF paths as-is."""
    pdfs: list[Path] = []
    seen: set[Path] = set()
    for path in inputs:
        path = path.resolve()
        if path.is_dir():
            found = sorted(
                {p.resolve() for p in list(path.glob("*.pdf")) + list(path.glob("*.PDF"))},
                key=lambda p: p.name.lower(),
            )
            for p in found:
                if p not in seen:
                    seen.add(p)
                    pdfs.append(p)
        elif path.suffix.lower() == ".pdf":
            if path not in seen:
                seen.add(path)
                pdfs.append(path)
        else:
            print(f"Skipping non-PDF path: {path}", file=sys.stderr)
    return pdfs


def run_one(pdf_path: Path, output_dir: Path, source_label: str | None = None) -> tuple[Path, Path]:
    """Analyse a single class/transcript PDF and write Excel + PDF reports."""
    label = source_label or pdf_path.stem
    students = parse_transcript_pdf(pdf_path)
    if not students:
        raise SystemExit(f"No student transcripts could be parsed from {pdf_path.name}.")

    with_data = sum(1 for s in students if s.subjects)
    print(f"[{label}] Parsed {len(students)} student(s); {with_data} with Semester 1 subject data.")
    if with_data == 0:
        print(
            f"WARNING: [{label}] No Semester 1 subjects detected.",
            file=sys.stderr,
        )

    analysis = build_analysis(students, label)
    stem = output_stem(label)
    output_dir.mkdir(parents=True, exist_ok=True)
    xlsx_path = output_dir / f"{stem}.xlsx"
    pdf_path_out = output_dir / f"{stem}.pdf"

    build_workbook(analysis, xlsx_path)
    print(f"[{label}] Excel workbook: {xlsx_path}")
    build_pdf_report(analysis, pdf_path_out)
    print(f"[{label}] PDF report:     {pdf_path_out}")
    return xlsx_path, pdf_path_out


def run_merged(inputs: list[Path], output_dir: Path, source_label: str | None = None) -> tuple[Path, Path]:
    """Merge all provided PDFs into one cohort analysis (opt-in via --merge)."""
    if not inputs:
        raise SystemExit("No input PDFs or folders provided.")

    label = source_label or "Combined Cohort"

    students = parse_inputs(inputs)
    if not students:
        raise SystemExit("No student transcripts could be parsed from the input PDF(s).")

    # Preserve each student's class from their source PDF filename
    for s in students:
        src_name = (s.source_file or "").split("#")[0]
        if src_name:
            s.class_name = Path(src_name).stem

    with_data = sum(1 for s in students if s.subjects)
    print(f"[merged] Parsed {len(students)} student(s); {with_data} with Semester 1 subject data.")

    analysis = build_analysis(
        students,
        label,
        study_area="All Courses",
        preserve_student_class=True,
    )
    stem = output_stem(label)
    output_dir.mkdir(parents=True, exist_ok=True)
    xlsx_path = output_dir / f"{stem}.xlsx"
    pdf_path = output_dir / f"{stem}.pdf"
    build_workbook(analysis, xlsx_path)
    print(f"[merged] Excel workbook: {xlsx_path}")
    build_pdf_report(analysis, pdf_path)
    print(f"[merged] PDF report:     {pdf_path}")
    return xlsx_path, pdf_path


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description=(
            "Analyse Semester 1 student transcript PDFs for Tema Methodist Day SHS "
            "and generate Excel + PDF academic performance reports. "
            "Each PDF is analysed separately by default."
        )
    )
    p.add_argument(
        "inputs",
        nargs="*",
        type=Path,
        help="PDF files and/or folders of PDFs. Defaults to ./input",
    )
    p.add_argument(
        "-o",
        "--output-dir",
        type=Path,
        default=Path("output"),
        help="Directory for generated reports (default: ./output)",
    )
    p.add_argument(
        "-n",
        "--name",
        type=str,
        default=None,
        help="Override class/source name (only valid with a single PDF, or with --merge)",
    )
    p.add_argument(
        "--merge",
        action="store_true",
        help="Merge all input PDFs into one combined report (default: one report per PDF)",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    inputs = list(args.inputs) if args.inputs else [Path("input")]
    missing = [str(p) for p in inputs if not p.exists()]
    if missing:
        print(f"Input path(s) not found: {', '.join(missing)}", file=sys.stderr)
        return 1

    if args.merge:
        if len(inputs) == 1 and inputs[0].is_dir():
            pdfs = collect_pdf_files(inputs)
            if not pdfs:
                print(
                    f"No PDF files found in {inputs[0].resolve()}.\n"
                    "Place transcript PDFs in the 'input' folder (or pass paths) and run again.",
                    file=sys.stderr,
                )
                return 1
        run_merged(inputs, args.output_dir, args.name)
        return 0

    pdfs = collect_pdf_files(inputs)
    if not pdfs:
        print(
            "No PDF files found.\n"
            "Place class transcript PDFs in the 'input' folder, or pass PDF paths.",
            file=sys.stderr,
        )
        return 1

    if args.name and len(pdfs) > 1:
        print(
            "WARNING: --name ignored when analysing multiple PDFs separately. "
            "Each output uses its own PDF filename.",
            file=sys.stderr,
        )

    print(f"Found {len(pdfs)} PDF file(s). Analysing each separately...")
    failures = 0
    for pdf in pdfs:
        label = args.name if (args.name and len(pdfs) == 1) else None
        try:
            run_one(pdf, args.output_dir, label)
        except SystemExit as exc:
            print(f"ERROR [{pdf.name}]: {exc}", file=sys.stderr)
            failures += 1
        except Exception as exc:  # noqa: BLE001
            print(f"ERROR [{pdf.name}]: {exc}", file=sys.stderr)
            failures += 1

    print(f"Done. {len(pdfs) - failures} succeeded, {failures} failed.")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
