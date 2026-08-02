"""Professionally formatted Excel workbook for academic performance analysis."""

from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, PieChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.series import DataPoint
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, OneCellAnchor
from openpyxl.drawing.xdr import XDRPositiveSize2D
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.utils.units import cm_to_EMU, inch_to_EMU
from openpyxl.worksheet.worksheet import Worksheet

from . import config
from .analyzer import student_band
from .grades import WASSCE_GRADE_ORDER
from .models import CohortMeta, StudentRecord


THIN = Border(
    left=Side(style="thin", color="BFBFBF"),
    right=Side(style="thin", color="BFBFBF"),
    top=Side(style="thin", color="BFBFBF"),
    bottom=Side(style="thin", color="BFBFBF"),
)


def _fill(hex_color: str) -> PatternFill:
    return PatternFill("solid", fgColor=hex_color)


def _font(bold: bool = False, size: int = 11, color: str = "000000") -> Font:
    return Font(name=config.FONT_NAME, bold=bold, size=size, color=color)


def _set_col_widths(ws: Worksheet, widths: dict[int, float]) -> None:
    for col, width in widths.items():
        ws.column_dimensions[get_column_letter(col)].width = width


def _write_title_block(ws: Worksheet, meta: CohortMeta, start_row: int = 1) -> int:
    ws.merge_cells(start_row=start_row, start_column=1, end_row=start_row, end_column=8)
    cell = ws.cell(start_row, 1, config.SCHOOL_NAME)
    cell.font = _font(True, 20, config.COLOR_PRIMARY)
    cell.alignment = Alignment(horizontal="left", vertical="center")

    ws.merge_cells(start_row=start_row + 1, start_column=1, end_row=start_row + 1, end_column=8)
    cell = ws.cell(start_row + 1, 1, config.REPORT_TITLE)
    cell.font = _font(True, 16, config.COLOR_SECONDARY)

    period = (
        f"Academic Period: {meta.level or '—'}  |  Class: {meta.source_label or '—'}  |  "
        f"{meta.semester}  |  Study Area: {meta.study_area or '—'}  |  "
        f"Year: {meta.year or '—'}  |  Cohort: {meta.total_cohort}"
    )
    ws.merge_cells(start_row=start_row + 2, start_column=1, end_row=start_row + 2, end_column=8)
    cell = ws.cell(start_row + 2, 1, period)
    cell.font = _font(False, 11, "44546A")
    ws.row_dimensions[start_row].height = 30
    ws.row_dimensions[start_row + 1].height = 24
    ws.row_dimensions[start_row + 2].height = 22
    return start_row + 4


def _style_header_row(ws: Worksheet, row: int, cols: int) -> None:
    for c in range(1, cols + 1):
        cell = ws.cell(row, c)
        cell.fill = _fill(config.COLOR_HEADER_BG)
        cell.font = _font(True, 11, config.COLOR_HEADER_FG)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN
    ws.row_dimensions[row].height = 40


def _style_data_cell(cell, center: bool = False) -> None:
    cell.border = THIN
    cell.alignment = Alignment(
        horizontal="center" if center else "left",
        vertical="center",
        wrap_text=True,
    )


def _fit_row_height(ws: Worksheet, row: int, text: str, width_chars: float = 40, min_h: float = 18, max_h: float = 90) -> None:
    """Estimate row height so wrapped text is not clipped."""
    if not text:
        ws.row_dimensions[row].height = min_h
        return
    lines = max(1, -(-len(str(text)) // max(int(width_chars), 1)))
    lines += str(text).count("\n")
    ws.row_dimensions[row].height = min(max_h, max(min_h, 14 + lines * 12))


def write_cover(ws: Worksheet, analysis: dict) -> None:
    meta: CohortMeta = analysis["meta"]
    overview = analysis["overview"]
    ws.sheet_view.showGridLines = False
    _set_col_widths(ws, {1: 3, 2: 28, 3: 22, 4: 22, 5: 22, 6: 22})

    ws.merge_cells("B2:F2")
    ws["B2"] = config.SCHOOL_NAME
    ws["B2"].font = _font(True, 24, config.COLOR_PRIMARY)

    ws.merge_cells("B3:F3")
    ws["B3"] = config.REPORT_TITLE
    ws["B3"].font = _font(True, 18, config.COLOR_SECONDARY)

    ws.merge_cells("B5:F5")
    ws["B5"] = "CONFIDENTIAL — FOR ACADEMIC LEADERSHIP USE"
    ws["B5"].font = _font(True, 10, config.COLOR_AMBER)

    info = [
        ("Academic Period (Level/Year)", meta.level or meta.year or "—"),
        ("Semester", meta.semester),
        ("Class", meta.source_label),
        ("Study Area", meta.study_area or "—"),
        ("Academic Year", meta.year or "—"),
        ("Total Cohort", meta.total_cohort),
        ("Source", meta.source_label),
        ("Students with Sem 1 data", overview["students_with_data"]),
        ("Subjects analysed", overview["subject_count"]),
    ]
    r = 7
    ws.cell(r, 2, "Report Parameters").font = _font(True, 13, config.COLOR_PRIMARY)
    r = 8
    for label, value in info:
        ws.cell(r, 2, label).font = _font(True, 11)
        ws.cell(r, 2).fill = _fill(config.COLOR_LIGHT_BLUE)
        ws.cell(r, 3, value).font = _font(False, 11)
        _style_data_cell(ws.cell(r, 2))
        _style_data_cell(ws.cell(r, 3))
        r += 1

    r += 1
    ws.cell(r, 2, "How to read this workbook").font = _font(True, 13, config.COLOR_PRIMARY)
    r += 1
    guides = [
        "1. Overview — KPIs, band charts, subject ranking, and key findings (Semester 1 only).",
        "2. Subject Performance — mean GPA, equivalent grade, grade breakdown, and insights.",
        "3. Grade Distribution — count of A1–F9 grades for every subject.",
        "4. Student band sheets — individual records; tied best subjects (green) and worst (red).",
        "5. Targeted Support — students with one or more subjects below C6.",
        "6. Critical Support — more than 4 subjects below C6 and/or CGPA < 2.0.",
        "7. Strategic Recommendations — prioritised actions for HODs and leadership.",
        "8. Rankings — subject and student league tables.",
    ]
    for g in guides:
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=6)
        ws.cell(r, 2, g).font = _font(False, 11)
        r += 1


def write_overview(ws: Worksheet, analysis: dict) -> None:
    """Merged Executive Summary + Dashboard: KPIs, charts, rankings, observations."""
    meta = analysis["meta"]
    overview = analysis["overview"]
    observations = analysis["observations"]
    stats = analysis["subject_stats"]
    row = _write_title_block(ws, meta)
    _set_col_widths(ws, {1: 30, 2: 16, 3: 12, 4: 14, 5: 12, 6: 14, 7: 14, 8: 14, 9: 14})

    ws.cell(row, 1, "Overview — Key Performance Indicators").font = _font(True, 13, config.COLOR_PRIMARY)
    row += 1

    # KPI tiles (at-a-glance)
    tiles = [
        ("Cohort Avg GPA", f"{overview['cohort_average_gpa']:.2f}", config.COLOR_LIGHT_BLUE),
        ("Lowest GPA", f"{overview['lowest_student_gpa']:.2f}", config.COLOR_LIGHT_RED),
        ("Highest GPA", f"{overview['highest_student_gpa']:.2f}", config.COLOR_LIGHT_GREEN),
        ("Subjects", overview["subject_count"], config.COLOR_LIGHT_AMBER),
        ("Support Flagged", overview["support_count"], config.COLOR_LIGHT_RED),
        ("Critical Support", overview["critical_support_count"], config.COLOR_SUPPORT),
    ]
    for i, (label, value, color) in enumerate(tiles):
        col = 1 + i
        ws.cell(row, col, label).font = _font(True, 10, "44546A")
        ws.cell(row, col).fill = _fill(color)
        ws.cell(row, col).alignment = Alignment(horizontal="center", wrap_text=True, vertical="center")
        ws.cell(row + 1, col, value).font = _font(True, 16, config.COLOR_PRIMARY)
        ws.cell(row + 1, col).fill = _fill(color)
        ws.cell(row + 1, col).alignment = Alignment(horizontal="center", vertical="center")
        _style_data_cell(ws.cell(row, col), True)
        _style_data_cell(ws.cell(row + 1, col), True)
    ws.row_dimensions[row].height = 32
    ws.row_dimensions[row + 1].height = 28
    row += 3

    top_subj = ", ".join(f"{n} ({g:.2f})" for n, g in overview["top_subjects"]) or "—"
    low_subj = ", ".join(f"{n} ({g:.2f})" for n, g in overview["lowest_subjects"]) or "—"
    detail_kpis = [
        ("Top subject(s) by mean GPA", top_subj),
        ("Lowest subject(s) by mean GPA", low_subj),
        ("Highest student GPA", f"{overview['highest_student_name']} — {overview['highest_student_gpa']:.2f}"),
    ]
    for i, h in enumerate(["Metric", "Value"], 1):
        ws.cell(row, i, h)
    _style_header_row(ws, row, 2)
    row += 1
    for metric, value in detail_kpis:
        ws.cell(row, 1, metric).font = _font(True, 11)
        ws.cell(row, 2, value)
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=5)
        _style_data_cell(ws.cell(row, 1))
        _style_data_cell(ws.cell(row, 2))
        _fit_row_height(ws, row, str(value), width_chars=70, min_h=22, max_h=48)
        row += 1

    row += 1
    ws.cell(row, 1, "GPA Band Distribution").font = _font(True, 13, config.COLOR_PRIMARY)
    row += 1
    total = max(overview["students_with_data"], 1)
    band_fills = {
        config.BAND_TOP[0]: config.COLOR_BAND_TOP,
        config.BAND_UPPER_MID[0]: config.COLOR_BAND_UPPER,
        config.BAND_LOWER_MID[0]: config.COLOR_BAND_LOWER,
        config.BAND_LOW[0]: config.COLOR_BAND_LOW,
    }
    for i, h in enumerate(["Band", "GPA Range", "Students", "% of Cohort"], 1):
        ws.cell(row, i, h)
    _style_header_row(ws, row, 4)
    band_header = row
    row += 1
    start_chart = row
    band_ranges = {
        config.BAND_TOP[0]: "GPA >= 3.00",
        config.BAND_UPPER_MID[0]: "GPA 2.50 - 2.99",
        config.BAND_LOWER_MID[0]: "GPA 2.00 - 2.49",
        config.BAND_LOW[0]: "GPA < 2.00",
    }
    for band, count in overview["band_counts"].items():
        ws.cell(row, 1, band)
        ws.cell(row, 2, band_ranges.get(band, "—"))
        ws.cell(row, 3, count)
        ws.cell(row, 4, round(100 * count / total, 1))
        for c in range(1, 5):
            _style_data_cell(ws.cell(row, c), center=(c > 1))
            ws.cell(row, c).fill = _fill(band_fills.get(band, "FFFFFF"))
        ws.row_dimensions[row].height = 22
        row += 1
    end_chart = row - 1

    # Pie beside band table, shifted 0.5" right; inline legend along the bottom
    pie = PieChart()
    pie.title = "GPA Band Share"
    labels = Reference(ws, min_col=1, min_row=start_chart, max_row=end_chart)
    data = Reference(ws, min_col=3, min_row=band_header, max_row=end_chart)
    pie.add_data(data, titles_from_data=True)
    pie.set_categories(labels)
    pie.dataLabels = DataLabelList()
    pie.dataLabels.showPercent = True
    pie.dataLabels.showVal = False
    pie.dataLabels.showCatName = False
    pie.width = 15
    pie.height = 11
    pie.varyColors = True
    # Explicit colorful slices (Top → Low). Chart style omitted so Excel doesn't force mono blue.
    pie_colors = ["2ECC71", "3498DB", "F1C40F", "E74C3C"]
    if pie.series:
        points = []
        for i, color in enumerate(pie_colors):
            pt = DataPoint(idx=i)
            pt.graphicalProperties = GraphicalProperties(solidFill=color)
            points.append(pt)
        pie.series[0].data_points = points
    if pie.legend:
        pie.legend.position = "b"
        pie.legend.overlay = False
    pie_anchor = OneCellAnchor(
        _from=AnchorMarker(
            col=5,  # column F
            colOff=inch_to_EMU(0.5),
            row=band_header - 1,
            rowOff=0,
        ),
        ext=XDRPositiveSize2D(cx=cm_to_EMU(pie.width), cy=cm_to_EMU(pie.height)),
    )
    ws.add_chart(pie, pie_anchor)

    # Subject ranking under band table (left column stays primary reading path)
    row = end_chart + 2
    ws.cell(row, 1, "Subject Ranking (Mean GPA)").font = _font(True, 12, config.COLOR_PRIMARY)
    row += 1
    for i, h in enumerate(["Subject", "Rank", "Mean GPA", "Equiv. Grade", "Pass %"], 1):
        ws.cell(row, i, h)
    _style_header_row(ws, row, 5)
    row += 1
    for idx, s in enumerate(stats, 1):
        ws.cell(row, 1, s.name)
        ws.cell(row, 2, idx)
        ws.cell(row, 3, s.mean_gpa)
        ws.cell(row, 4, s.equivalent_grade)
        ws.cell(row, 5, s.pass_rate)
        for c in range(1, 6):
            _style_data_cell(ws.cell(row, c), center=(c != 1))
        if idx == 1:
            ws.cell(row, 1).fill = _fill(config.COLOR_LIGHT_GREEN)
        if idx == len(stats) and len(stats) > 1:
            ws.cell(row, 1).fill = _fill(config.COLOR_LIGHT_RED)
        ws.row_dimensions[row].height = 24
        row += 1

    # Leave space so floating charts do not cover observations
    row = max(row, band_header + 20) + 1
    ws.cell(row, 1, "Key Observations").font = _font(True, 13, config.COLOR_PRIMARY)
    row += 1
    for obs in observations:
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=8)
        ws.cell(row, 1, f"• {obs}").alignment = Alignment(wrap_text=True, vertical="center")
        _fit_row_height(ws, row, obs, width_chars=100, min_h=28, max_h=80)
        row += 1


def write_subject_performance(ws: Worksheet, analysis: dict) -> None:
    meta = analysis["meta"]
    stats = analysis["subject_stats"]
    observations = analysis["observations"]
    row = _write_title_block(ws, meta)
    _set_col_widths(ws, {1: 30, 2: 12, 3: 13, 4: 10, 5: 10, 6: 10, 7: 8, 8: 10, 9: 48, 10: 55})

    ws.cell(row, 1, "2. Subject-Level Performance Summary").font = _font(True, 13, config.COLOR_PRIMARY)
    row += 1

    headers = [
        "Subject", "Mean GPA", "Equiv. Grade", "Min", "Max", "Stdev", "N", "Pass %",
        "Grade Breakdown", "Insight",
    ]
    for i, h in enumerate(headers, 1):
        ws.cell(row, i, h)
    _style_header_row(ws, row, len(headers))
    header_row = row
    row += 1
    data_start = row

    for s in stats:
        values = [
            s.name, s.mean_gpa, s.equivalent_grade, s.min_gpa,
            s.max_gpa, s.stdev_gpa, s.count, s.pass_rate, s.grade_breakdown, s.insight,
        ]
        for i, v in enumerate(values, 1):
            cell = ws.cell(row, i, v)
            _style_data_cell(cell, center=(i > 1 and i < 9))
        # Colour mean GPA
        mean_cell = ws.cell(row, 2)
        if s.mean_gpa >= 3.0:
            mean_cell.fill = _fill(config.COLOR_LIGHT_GREEN)
        elif s.mean_gpa < 2.0:
            mean_cell.fill = _fill(config.COLOR_LIGHT_RED)
        elif s.mean_gpa < 2.4:
            mean_cell.fill = _fill(config.COLOR_LIGHT_AMBER)
        grade_cell = ws.cell(row, 3)
        grade_cell.font = _font(True, 11)
        if s.equivalent_grade in {"A1", "B2", "B3"}:
            grade_cell.fill = _fill(config.COLOR_LIGHT_GREEN)
        elif s.equivalent_grade in {"D7", "E8", "F9"}:
            grade_cell.fill = _fill(config.COLOR_LIGHT_RED)
        elif s.equivalent_grade in {"C4", "C5", "C6"}:
            grade_cell.fill = _fill(config.COLOR_LIGHT_AMBER)
        _fit_row_height(ws, row, f"{s.grade_breakdown} {s.insight}", width_chars=50, min_h=36, max_h=100)
        row += 1
    data_end = row - 1

    if data_end >= data_start:
        ws.conditional_formatting.add(
            f"B{data_start}:B{data_end}",
            ColorScaleRule(
                start_type="num", start_value=0, start_color=config.COLOR_RED,
                mid_type="num", mid_value=2.5, mid_color=config.COLOR_AMBER,
                end_type="num", end_value=4, end_color=config.COLOR_GREEN,
            ),
        )

        chart = BarChart()
        chart.type = "col"
        chart.title = "Subject Mean GPA Ranking"
        chart.y_axis.title = "Mean GPA"
        chart.x_axis.title = "Subject"
        data = Reference(ws, min_col=2, min_row=header_row, max_row=data_end)
        cats = Reference(ws, min_col=1, min_row=data_start, max_row=data_end)
        chart.add_data(data, titles_from_data=True)
        chart.set_categories(cats)
        chart.shape = 4
        chart.width = 20
        chart.height = 12
        if chart.legend:
            chart.legend.position = "b"

    # Observations first, then chart below so it never covers table/text
    row = data_end + 2 if data_end >= data_start else row + 2
    ws.cell(row, 1, "General Key Observations").font = _font(True, 13, config.COLOR_PRIMARY)
    row += 1
    for obs in observations:
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=10)
        ws.cell(row, 1, f"• {obs}").alignment = Alignment(wrap_text=True, vertical="center")
        _fit_row_height(ws, row, obs, width_chars=90, min_h=28, max_h=80)
        row += 1

    if data_end >= data_start:
        row += 2
        ws.add_chart(chart, f"A{row}")


def write_grade_distribution(ws: Worksheet, analysis: dict) -> None:
    """Matrix of grade counts per subject (A1–F9)."""
    meta = analysis["meta"]
    stats = analysis["subject_stats"]
    row = _write_title_block(ws, meta)
    _set_col_widths(
        ws,
        {1: 30, **{i + 2: 9 for i in range(len(WASSCE_GRADE_ORDER))}, len(WASSCE_GRADE_ORDER) + 2: 10},
    )

    ws.cell(row, 1, "Grade Distribution by Subject").font = _font(True, 13, config.COLOR_PRIMARY)
    row += 1
    ws.cell(row, 1, "Count of students achieving each grade (Semester 1).").font = _font(False, 10, "44546A")
    row += 1

    headers = ["Subject", *WASSCE_GRADE_ORDER, "Total"]
    for i, h in enumerate(headers, 1):
        ws.cell(row, i, h)
    _style_header_row(ws, row, len(headers))
    row += 1

    for s in stats:
        ws.cell(row, 1, s.name)
        _style_data_cell(ws.cell(row, 1))
        for i, grade in enumerate(WASSCE_GRADE_ORDER):
            count = s.grade_counts.get(grade, 0)
            cell = ws.cell(row, 2 + i, count if count else "")
            _style_data_cell(cell, True)
            if count:
                if grade in {"A1", "B2", "B3"}:
                    cell.fill = _fill(config.COLOR_LIGHT_GREEN)
                elif grade in {"D7", "E8", "F9"}:
                    cell.fill = _fill(config.COLOR_LIGHT_RED)
                elif grade in {"C4", "C5", "C6"}:
                    cell.fill = _fill(config.COLOR_LIGHT_AMBER)
        total_cell = ws.cell(row, 2 + len(WASSCE_GRADE_ORDER), s.count)
        _style_data_cell(total_cell, True)
        ws.row_dimensions[row].height = 22
        row += 1


def _all_subject_names(students: list[StudentRecord]) -> list[str]:
    names: list[str] = []
    seen: set[str] = set()
    for s in students:
        for sub in s.subjects:
            if sub.name not in seen:
                seen.add(sub.name)
                names.append(sub.name)
    return names


def write_student_band_sheet(ws: Worksheet, analysis: dict, band_name: str) -> None:
    meta = analysis["meta"]
    show_class = bool(analysis.get("show_student_class"))
    students: list[StudentRecord] = analysis["bands"].get(band_name, [])
    subjects = _all_subject_names(analysis["students"])
    row = _write_title_block(ws, meta)

    subject_start = 5 if show_class else 4
    widths = {1: 5, 2: 16, 3: 26}
    if show_class:
        widths[4] = 18
    widths.update({subject_start + i: 14 for i in range(len(subjects))})
    widths[subject_start + len(subjects)] = 10
    widths[subject_start + len(subjects) + 1] = 14
    _set_col_widths(ws, widths)

    ws.cell(row, 1, f"Individual Student Performance — {band_name}").font = _font(True, 13, config.COLOR_PRIMARY)
    row += 1
    ws.cell(row, 1, f"Criteria: { _band_criteria(band_name) }  |  Count: {len(students)}").font = _font(False, 10, "44546A")
    row += 1

    headers = ["#", "Student ID", "Name"]
    if show_class:
        headers.append("Class")
    headers.extend([*subjects, "GPA", "Credits Earned"])
    for i, h in enumerate(headers, 1):
        ws.cell(row, i, h)
    _style_header_row(ws, row, len(headers))
    row += 1

    if not students:
        ws.cell(row, 1, "No students in this band.")
        return

    for idx, s in enumerate(students, 1):
        by_name = {sub.name: sub for sub in s.subjects}
        best_names = {sub.name for sub in s.best_subjects}
        worst_names = {sub.name for sub in s.worst_subjects}
        ws.cell(row, 1, idx)
        ws.cell(row, 2, s.student_id)
        ws.cell(row, 3, s.name)
        col = 4
        if show_class:
            ws.cell(row, col, s.class_name)
            col += 1
        for subj in subjects:
            cell = ws.cell(row, col)
            if subj in by_name:
                result = by_name[subj]
                cell.value = f"{result.grade_raw} ({result.gpa:.2f})"
                if subj in best_names:
                    cell.fill = _fill(config.COLOR_LIGHT_GREEN)
                    cell.font = _font(True, 11, config.COLOR_GREEN)
                elif subj in worst_names:
                    cell.fill = _fill(config.COLOR_LIGHT_RED)
                    cell.font = _font(True, 11, config.COLOR_RED)
            else:
                cell.value = "—"
            _style_data_cell(cell, True)
            col += 1
        gpa_col = col
        cred_col = gpa_col + 1
        ws.cell(row, gpa_col, s.average_gpa)
        ws.cell(row, cred_col, s.display_credits)
        for c in range(1, (5 if show_class else 4)):
            _style_data_cell(ws.cell(row, c), center=(c == 1))
        _style_data_cell(ws.cell(row, gpa_col), True)
        _style_data_cell(ws.cell(row, cred_col), True)
        avg_cell = ws.cell(row, gpa_col)
        if s.average_gpa >= 3.00:
            avg_cell.fill = _fill(config.COLOR_BAND_TOP)
        elif s.average_gpa >= 2.50:
            avg_cell.fill = _fill(config.COLOR_BAND_UPPER)
        elif s.average_gpa >= 2.00:
            avg_cell.fill = _fill(config.COLOR_BAND_LOWER)
        else:
            avg_cell.fill = _fill(config.COLOR_BAND_LOW)
        ws.row_dimensions[row].height = 28
        row += 1

    # Legend
    row += 1
    ws.cell(row, 1, "Legend:").font = _font(True, 10)
    ws.cell(row, 2, "Best subject(s)").fill = _fill(config.COLOR_LIGHT_GREEN)
    ws.cell(row, 3, "Worst subject(s)").fill = _fill(config.COLOR_LIGHT_RED)


def _band_criteria(band_name: str) -> str:
    mapping = {
        config.BAND_TOP[0]: "GPA >= 3.00",
        config.BAND_UPPER_MID[0]: "GPA 2.50 – 2.99",
        config.BAND_LOWER_MID[0]: "GPA 2.00 – 2.49",
        config.BAND_LOW[0]: "GPA < 2.00",
    }
    return mapping.get(band_name, "")


def write_support_sheet(ws: Worksheet, analysis: dict) -> None:
    meta = analysis["meta"]
    support = analysis["support"]
    show_class = bool(analysis.get("show_student_class"))
    row = _write_title_block(ws, meta)
    if show_class:
        _set_col_widths(ws, {1: 6, 2: 16, 3: 26, 4: 18, 5: 10, 6: 10, 7: 12, 8: 40, 9: 48})
    else:
        _set_col_widths(ws, {1: 6, 2: 16, 3: 26, 4: 10, 5: 10, 6: 12, 7: 42, 8: 50})

    ws.cell(row, 1, "Students Requiring Targeted Academic Support").font = _font(True, 13, config.COLOR_PRIMARY)
    row += 1
    ws.cell(
        row, 1,
        "Flagged when one or more subjects are graded below C6 (D7, E8, F9).  "
        f"|  Count: {len(support)}",
    ).font = _font(False, 10, "44546A")
    row += 1

    headers = ["#", "Student ID", "Name"]
    if show_class:
        headers.append("Class")
    headers.extend(["GPA", "Below C6", "Critical?", "Subjects Below C6", "Detail"])
    for i, h in enumerate(headers, 1):
        ws.cell(row, i, h)
    _style_header_row(ws, row, len(headers))
    row += 1

    if not support:
        ws.cell(row, 1, "No students currently flagged for targeted support.")
        return

    for idx, item in enumerate(support, 1):
        vals = [idx, item["student_id"], item["name"]]
        if show_class:
            vals.append(item.get("class_name", ""))
        vals.extend(
            [
                item["average_gpa"],
                item.get("weak_count", ""),
                "Yes" if item.get("is_critical") else "No",
                item["subjects_needing_support"],
                item["reason"],
            ]
        )
        for i, v in enumerate(vals, 1):
            cell = ws.cell(row, i, v)
            center_cols = {1, 4 + (1 if show_class else 0), 5 + (1 if show_class else 0), 6 + (1 if show_class else 0)}
            _style_data_cell(cell, center=(i in center_cols))
            cell.fill = _fill(config.COLOR_CRITICAL_ROW if item.get("is_critical") else config.COLOR_SUPPORT)
        _fit_row_height(ws, row, f"{item['subjects_needing_support']} {item['reason']}", width_chars=45, min_h=36, max_h=90)
        row += 1


def write_critical_support_sheet(ws: Worksheet, analysis: dict) -> None:
    meta = analysis["meta"]
    critical = analysis.get("critical_support", [])
    show_class = bool(analysis.get("show_student_class"))
    row = _write_title_block(ws, meta)
    if show_class:
        _set_col_widths(ws, {1: 6, 2: 16, 3: 26, 4: 18, 5: 10, 6: 12, 7: 40, 8: 50})
    else:
        _set_col_widths(ws, {1: 6, 2: 16, 3: 26, 4: 10, 5: 12, 6: 42, 7: 55})

    ws.cell(row, 1, "Students Requiring Critical Targeted Support").font = _font(True, 13, config.COLOR_CRITICAL)
    row += 1
    ws.cell(
        row, 1,
        f"Flagged when more than {config.CRITICAL_WEAK_SUBJECT_COUNT} subjects are below C6 "
        f"OR CGPA < {config.CRITICAL_CGPA_THRESHOLD:.1f}.  |  Count: {len(critical)}",
    ).font = _font(False, 10, "44546A")
    row += 1

    headers = ["#", "Student ID", "Name"]
    if show_class:
        headers.append("Class")
    headers.extend(["GPA", "# Below C6", "Subjects Below C6", "Reason"])
    for i, h in enumerate(headers, 1):
        ws.cell(row, i, h)
    _style_header_row(ws, row, len(headers))
    row += 1

    if not critical:
        ws.cell(row, 1, "No students currently flagged for critical targeted support.")
        return

    for idx, item in enumerate(critical, 1):
        vals = [idx, item["student_id"], item["name"]]
        if show_class:
            vals.append(item.get("class_name", ""))
        vals.extend(
            [
                item["average_gpa"],
                item.get("weak_count", 0),
                item["subjects_needing_support"],
                item["reason"],
            ]
        )
        for i, v in enumerate(vals, 1):
            cell = ws.cell(row, i, v)
            center_base = {1, 4 + (1 if show_class else 0), 5 + (1 if show_class else 0)}
            _style_data_cell(cell, center=(i in center_base))
            cell.fill = _fill(config.COLOR_CRITICAL_ROW)
        _fit_row_height(ws, row, f"{item['subjects_needing_support']} {item['reason']}", width_chars=45, min_h=36, max_h=90)
        row += 1


def write_recommendations(ws: Worksheet, analysis: dict) -> None:
    meta = analysis["meta"]
    recs = analysis["recommendations"]
    row = _write_title_block(ws, meta)
    _set_col_widths(ws, {1: 6, 2: 12, 3: 24, 4: 55, 5: 45})

    ws.cell(row, 1, "4. Strategic Recommendations").font = _font(True, 13, config.COLOR_PRIMARY)
    row += 1

    headers = ["#", "Priority", "Theme", "Recommendation", "Rationale"]
    for i, h in enumerate(headers, 1):
        ws.cell(row, i, h)
    _style_header_row(ws, row, len(headers))
    row += 1

    priority_fill = {
        "High": config.COLOR_LIGHT_RED,
        "Medium": config.COLOR_LIGHT_AMBER,
        "Low": config.COLOR_LIGHT_GREEN,
    }
    for idx, rec in enumerate(recs, 1):
        vals = [idx, rec["priority"], rec["theme"], rec["recommendation"], rec["rationale"]]
        for i, v in enumerate(vals, 1):
            cell = ws.cell(row, i, v)
            _style_data_cell(cell, center=(i <= 2))
        ws.cell(row, 2).fill = _fill(priority_fill.get(rec["priority"], "FFFFFF"))
        ws.cell(row, 2).font = _font(True, 11)
        _fit_row_height(ws, row, f"{rec['recommendation']} {rec['rationale']}", width_chars=50, min_h=40, max_h=100)
        row += 1


def write_rankings(ws: Worksheet, analysis: dict) -> None:
    meta = analysis["meta"]
    students = [s for s in analysis["students"] if s.subjects]
    stats = analysis["subject_stats"]
    row = _write_title_block(ws, meta)
    _set_col_widths(ws, {1: 8, 2: 14, 3: 28, 4: 12, 5: 22, 6: 8, 7: 28, 8: 12})

    ws.cell(row, 1, "Rankings").font = _font(True, 13, config.COLOR_PRIMARY)
    row += 1

    ws.cell(row, 1, "Student League Table").font = _font(True, 12, config.COLOR_SECONDARY)
    row += 1
    for i, h in enumerate(["Rank", "Student ID", "Name", "GPA", "Band"], 1):
        ws.cell(row, i, h)
    _style_header_row(ws, row, 5)
    row += 1
    ranked = sorted(students, key=lambda s: (-s.average_gpa, s.name.lower()))
    for idx, s in enumerate(ranked, 1):
        vals = [idx, s.student_id, s.name, s.average_gpa, student_band(s.average_gpa)]
        for i, v in enumerate(vals, 1):
            cell = ws.cell(row, i, v)
            _style_data_cell(cell, center=(i in {1, 4}))
        if idx <= 3:
            ws.cell(row, 3).fill = _fill(config.COLOR_LIGHT_GREEN)
        row += 1

    row += 2
    ws.cell(row, 1, "Subject League Table").font = _font(True, 12, config.COLOR_SECONDARY)
    row += 1
    for i, h in enumerate(["Subject", "Rank", "Mean GPA", "Equiv. Grade", "Pass %", "Distinction %"], 1):
        ws.cell(row, i, h)
    _style_header_row(ws, row, 6)
    row += 1
    for idx, s in enumerate(stats, 1):
        vals = [s.name, idx, s.mean_gpa, s.equivalent_grade, s.pass_rate, s.distinction_rate]
        for i, v in enumerate(vals, 1):
            _style_data_cell(ws.cell(row, i, v), center=(i != 1))
        row += 1


def write_all_students(ws: Worksheet, analysis: dict) -> None:
    """Flat roster for filtering / pivot use."""
    meta = analysis["meta"]
    students = analysis["students"]
    subjects = _all_subject_names(students)
    row = _write_title_block(ws, meta)
    headers = ["Student ID", "Name", "Programme", "Class", *subjects, "GPA", "Credits Earned", "Band"]
    for i, h in enumerate(headers, 1):
        ws.cell(row, i, h)
    _style_header_row(ws, row, len(headers))
    _set_col_widths(ws, {i: 14 for i in range(1, len(headers) + 1)})
    ws.column_dimensions["B"].width = 26
    row += 1

    for s in sorted(students, key=lambda x: (-x.average_gpa, x.name.lower())):
        by_name = {sub.name: sub for sub in s.subjects}
        best_names = {sub.name for sub in s.best_subjects}
        worst_names = {sub.name for sub in s.worst_subjects}
        ws.cell(row, 1, s.student_id)
        ws.cell(row, 2, s.name)
        ws.cell(row, 3, s.programme)
        ws.cell(row, 4, s.class_name)
        for j, subj in enumerate(subjects):
            cell = ws.cell(row, 5 + j)
            if subj in by_name:
                result = by_name[subj]
                cell.value = result.gpa
                if subj in best_names:
                    cell.fill = _fill(config.COLOR_LIGHT_GREEN)
                elif subj in worst_names:
                    cell.fill = _fill(config.COLOR_LIGHT_RED)
            else:
                cell.value = None
            _style_data_cell(cell, True)
        gpa_col = 5 + len(subjects)
        ws.cell(row, gpa_col, s.average_gpa)
        ws.cell(row, gpa_col + 1, s.display_credits)
        ws.cell(row, gpa_col + 2, student_band(s.average_gpa) if s.subjects else "No data")
        for c in range(1, 5):
            _style_data_cell(ws.cell(row, c))
        _style_data_cell(ws.cell(row, gpa_col), True)
        _style_data_cell(ws.cell(row, gpa_col + 1), True)
        _style_data_cell(ws.cell(row, gpa_col + 2))
        row += 1


def build_workbook(analysis: dict, output_path: Path) -> Path:
    wb = Workbook()

    ws_cover = wb.active
    ws_cover.title = "Cover"
    write_cover(ws_cover, analysis)

    ws_overview = wb.create_sheet("Overview")
    write_overview(ws_overview, analysis)

    ws_subj = wb.create_sheet("Subject Performance")
    write_subject_performance(ws_subj, analysis)

    ws_grades = wb.create_sheet("Grade Distribution")
    write_grade_distribution(ws_grades, analysis)

    band_sheets = [
        (config.BAND_TOP[0], "Top Performers"),
        (config.BAND_UPPER_MID[0], "Upper-Mid Performers"),
        (config.BAND_LOWER_MID[0], "Lower-Mid Performers"),
        (config.BAND_LOW[0], "Low Performers"),
    ]
    for band_name, sheet_name in band_sheets:
        ws = wb.create_sheet(sheet_name[:31])
        write_student_band_sheet(ws, analysis, band_name)

    ws_support = wb.create_sheet("Targeted Support")
    write_support_sheet(ws_support, analysis)

    ws_critical = wb.create_sheet("Critical Support")
    write_critical_support_sheet(ws_critical, analysis)

    ws_rec = wb.create_sheet("Recommendations")
    write_recommendations(ws_rec, analysis)

    ws_rank = wb.create_sheet("Rankings")
    write_rankings(ws_rank, analysis)

    ws_all = wb.create_sheet("All Students Data")
    write_all_students(ws_all, analysis)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path
