"""Professionally formatted PDF report for academic performance analysis."""

from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Flowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from . import config
from .grades import WASSCE_GRADE_ORDER
from .models import CohortMeta

BAND_RANGE_LABELS = {
    config.BAND_TOP[0]: f"{config.BAND_TOP[0]} (GPA >= 3.00)",
    config.BAND_UPPER_MID[0]: f"{config.BAND_UPPER_MID[0]} (GPA 2.50 - 2.99)",
    config.BAND_LOWER_MID[0]: f"{config.BAND_LOWER_MID[0]} (GPA 2.00 - 2.49)",
    config.BAND_LOW[0]: f"{config.BAND_LOW[0]} (GPA < 2.00)",
}

BAND_COLORS = {
    config.BAND_TOP[0]: colors.HexColor(f"#{config.COLOR_BAND_TOP}"),
    config.BAND_UPPER_MID[0]: colors.HexColor(f"#{config.COLOR_BAND_UPPER}"),
    config.BAND_LOWER_MID[0]: colors.HexColor(f"#{config.COLOR_BAND_LOWER}"),
    config.BAND_LOW[0]: colors.HexColor(f"#{config.COLOR_BAND_LOW}"),
}

PRIORITY_COLORS = {
    "High": colors.HexColor(f"#{config.COLOR_LIGHT_RED}"),
    "Medium": colors.HexColor(f"#{config.COLOR_LIGHT_AMBER}"),
    "Low": colors.HexColor(f"#{config.COLOR_LIGHT_GREEN}"),
}

NAVY = colors.HexColor(f"#{config.COLOR_PRIMARY}")
TEAL = colors.HexColor(f"#{config.COLOR_SECONDARY}")
MUTED = colors.HexColor("#5D6D7E")
LINE = colors.HexColor("#D5D8DC")
SOFT_BG = colors.HexColor("#F4F7FA")
WHITE = colors.white


class AccentRule(Flowable):
    """Thin horizontal accent line."""

    def __init__(self, width, color=NAVY, thickness=1.2):
        super().__init__()
        self.rule_width = width
        self.color = color
        self.thickness = thickness
        self.height = thickness + 2

    def draw(self):
        self.canv.setStrokeColor(self.color)
        self.canv.setLineWidth(self.thickness)
        self.canv.line(0, 1, self.rule_width, 1)


def _styles():
    base = getSampleStyleSheet()
    return {
        "school": ParagraphStyle(
            "School",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=20,
            textColor=NAVY,
            spaceAfter=2,
            alignment=TA_CENTER,
            leading=24,
        ),
        "title": ParagraphStyle(
            "ReportTitle",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=13,
            textColor=TEAL,
            spaceBefore=2,
            spaceAfter=10,
            alignment=TA_CENTER,
            leading=16,
        ),
        "h2": ParagraphStyle(
            "H2",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=11,
            textColor=WHITE,
            spaceBefore=0,
            spaceAfter=0,
            leading=14,
        ),
        "h3": ParagraphStyle(
            "H3",
            parent=base["Heading3"],
            fontName="Helvetica-Bold",
            fontSize=10,
            textColor=NAVY,
            spaceBefore=8,
            spaceAfter=4,
            leading=13,
        ),
        "body": ParagraphStyle(
            "Body",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#2C3E50"),
            alignment=TA_LEFT,
        ),
        "bullet": ParagraphStyle(
            "Bullet",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=11,
            leftIndent=8,
            spaceAfter=3,
            textColor=colors.HexColor("#2C3E50"),
        ),
        "meta": ParagraphStyle(
            "Meta",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8,
            textColor=MUTED,
            alignment=TA_CENTER,
            leading=11,
        ),
        "kpi_label": ParagraphStyle(
            "KpiLabel",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.5,
            textColor=MUTED,
            alignment=TA_CENTER,
            leading=9,
        ),
        "kpi_value": ParagraphStyle(
            "KpiValue",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=11,
            textColor=NAVY,
            alignment=TA_CENTER,
            leading=13,
        ),
        "small": ParagraphStyle(
            "Small",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=10,
            textColor=colors.HexColor("#2C3E50"),
        ),
        "cell": ParagraphStyle(
            "Cell",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.5,
            leading=9,
            textColor=colors.HexColor("#2C3E50"),
        ),
        "footer": ParagraphStyle(
            "Footer",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.5,
            textColor=MUTED,
            alignment=TA_CENTER,
        ),
    }


def _esc(text: str) -> str:
    return str(text or "—").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _p(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(_esc(text), style)


def _section_banner(title: str, styles, width: float, bg=NAVY) -> Table:
    banner = Table(
        [[Paragraph(title, styles["h2"])]],
        colWidths=[width],
    )
    banner.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), bg),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    return banner


def _meta_strip(meta: CohortMeta, styles, width: float) -> Table:
    items = [
        ("Level", meta.level or "—"),
        ("Class", meta.source_label or "—"),
        ("Semester", meta.semester or "—"),
        ("Study Area", meta.study_area or "—"),
        ("Year", meta.year or "—"),
        ("Cohort", str(meta.total_cohort)),
    ]
    cells = []
    for label, value in items:
        cells.append(
            [
                Paragraph(f"<font color='#5D6D7E' size='7'>{_esc(label)}</font><br/>"
                          f"<b><font color='#1B4F72' size='9'>{_esc(value)}</font></b>",
                          styles["meta"])
            ]
        )
    col_w = width / len(items)
    t = Table([cells], colWidths=[col_w] * len(items))
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), SOFT_BG),
                ("BOX", (0, 0), (-1, -1), 0.6, LINE),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, LINE),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return t


def _kpi_cards(overview: dict, styles, width: float) -> Table:
    top_subj = ", ".join(f"{n} ({g:.2f})" for n, g in overview["top_subjects"]) or "—"
    low_subj = ", ".join(f"{n} ({g:.2f})" for n, g in overview["lowest_subjects"]) or "—"
    cards = [
        ("Cohort Avg GPA", f"{overview['cohort_average_gpa']:.2f}"),
        ("Highest Student", f"{overview['highest_student_name']} ({overview['highest_student_gpa']:.2f})"),
        ("Top Subject(s)", top_subj),
        ("Lowest Subject(s)", low_subj),
        ("Targeted Support", str(overview["support_count"])),
        ("Critical Support", str(overview["critical_support_count"])),
    ]
    row1 = cards[:3]
    row2 = cards[3:]
    col_w = width / 3

    def _card(label: str, value: str):
        return [
            Paragraph(_esc(label), styles["kpi_label"]),
            Paragraph(_esc(value), styles["kpi_value"]),
        ]

    data = [
        [_card(a, b) for a, b in row1],
        [_card(a, b) for a, b in row2],
    ]
    # Flatten to nested tables for each card
    grid = []
    for row in data:
        grid_row = []
        for label_p, value_p in row:
            card = Table([[label_p], [value_p]], colWidths=[col_w - 4])
            card.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), SOFT_BG),
                        ("BOX", (0, 0), (-1, -1), 0.5, LINE),
                        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                        ("TOPPADDING", (0, 0), (-1, -1), 5),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                        ("LEFTPADDING", (0, 0), (-1, -1), 4),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ]
                )
            )
            grid_row.append(card)
        grid.append(grid_row)

    t = Table(grid, colWidths=[col_w] * 3, hAlign="CENTER")
    t.setStyle(
        TableStyle(
            [
                ("LEFTPADDING", (0, 0), (-1, -1), 2),
                ("RIGHTPADDING", (0, 0), (-1, -1), 2),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ]
        )
    )
    return t


def _table(data, col_widths=None, band_fill_col: int | None = None, band_name_getter=None):
    t = Table(data, colWidths=col_widths, repeatRows=1)
    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8),
        ("FONTSIZE", (0, 1), (-1, -1), 7.5),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.35, LINE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, SOFT_BG]),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    t.setStyle(TableStyle(style_cmds))
    return t


def _header_footer(canvas, doc):
    canvas.saveState()
    page_w, _ = A4
    # Top accent bar
    canvas.setFillColor(NAVY)
    canvas.rect(0, A4[1] - 8, page_w, 8, fill=1, stroke=0)
    canvas.setFillColor(TEAL)
    canvas.rect(0, A4[1] - 11, page_w, 3, fill=1, stroke=0)

    # Footer
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.6)
    canvas.line(1.5 * cm, 1.5 * cm, page_w - 1.5 * cm, 1.5 * cm)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(1.5 * cm, 1.05 * cm, config.SCHOOL_NAME)
    canvas.drawCentredString(page_w / 2, 1.05 * cm, config.REPORT_TITLE)
    canvas.drawRightString(page_w - 1.5 * cm, 1.05 * cm, f"Page {doc.page}")
    canvas.restoreState()


def build_pdf_report(analysis: dict, output_path: Path) -> Path:
    meta: CohortMeta = analysis["meta"]
    overview = analysis["overview"]
    styles = _styles()
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    page_width = A4[0] - 3 * cm

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=1.6 * cm,
        bottomMargin=2.0 * cm,
        title=config.REPORT_TITLE,
        author=config.SCHOOL_NAME,
    )
    story: list = []

    # Cover / title block
    story.append(Paragraph(config.SCHOOL_NAME, styles["school"]))
    story.append(Paragraph(config.REPORT_TITLE.upper(), styles["title"]))
    story.append(AccentRule(page_width, TEAL, 1.5))
    story.append(Spacer(1, 8))
    story.append(_meta_strip(meta, styles, page_width))
    story.append(Spacer(1, 12))

    # 1. Overview
    story.append(_section_banner("1.  Overview — Key Performance Indicators", styles, page_width))
    story.append(Spacer(1, 8))
    story.append(_kpi_cards(overview, styles, page_width))
    story.append(Spacer(1, 10))

    story.append(Paragraph("GPA Band Distribution", styles["h3"]))
    band_rows = [["GPA Band", "GPA Range", "Students", "% of Cohort"]]
    total = max(overview["students_with_data"], 1)
    band_ranges = {
        config.BAND_TOP[0]: "GPA >= 3.00",
        config.BAND_UPPER_MID[0]: "GPA 2.50 - 2.99",
        config.BAND_LOWER_MID[0]: "GPA 2.00 - 2.49",
        config.BAND_LOW[0]: "GPA < 2.00",
    }
    band_data_rows = []
    for band, count in overview["band_counts"].items():
        band_rows.append(
            [band, band_ranges.get(band, "—"), str(count), f"{100 * count / total:.1f}%"]
        )
        band_data_rows.append(band)
    band_table = _table(band_rows, col_widths=[5.2 * cm, 4 * cm, 3.4 * cm, 3.4 * cm])
    # Tint band rows
    extra = []
    for i, band in enumerate(band_data_rows, start=1):
        fill = BAND_COLORS.get(band)
        if fill:
            extra.append(("BACKGROUND", (0, i), (-1, i), fill))
    if extra:
        band_table.setStyle(TableStyle(extra))
    story.append(band_table)
    story.append(Spacer(1, 8))

    story.append(Paragraph("Key Observations", styles["h3"]))
    for obs in analysis["observations"]:
        story.append(Paragraph(f"• { _esc(obs) }", styles["bullet"]))

    story.append(Spacer(1, 10))

    # 2. Subject performance
    story.append(_section_banner("2.  Subject-Level Performance Summary", styles, page_width))
    story.append(Spacer(1, 8))
    subj_rows = [["Subject", "Mean GPA", "Equiv.", "Min", "Max", "Pass %", "N"]]
    for s in analysis["subject_stats"]:
        subj_rows.append(
            [
                _p(s.name, styles["cell"]),
                f"{s.mean_gpa:.2f}",
                s.equivalent_grade,
                f"{s.min_gpa:.2f}",
                f"{s.max_gpa:.2f}",
                f"{s.pass_rate:.0f}%",
                str(s.count),
            ]
        )
    story.append(
        _table(
            subj_rows,
            col_widths=[5.2 * cm, 2.0 * cm, 1.8 * cm, 1.6 * cm, 1.6 * cm, 1.8 * cm, 1.4 * cm],
        )
    )
    story.append(Spacer(1, 8))

    story.append(Paragraph("Grade Count Matrix", styles["h3"]))
    grade_matrix = [["Subject", *WASSCE_GRADE_ORDER, "Total"]]
    for s in analysis["subject_stats"]:
        grade_matrix.append(
            [
                _p(s.name, styles["cell"]),
                *[str(s.grade_counts.get(g, 0) or "") for g in WASSCE_GRADE_ORDER],
                str(s.count),
            ]
        )
    story.append(
        _table(
            grade_matrix,
            col_widths=[3.2 * cm] + [1.2 * cm] * len(WASSCE_GRADE_ORDER) + [1.2 * cm],
        )
    )
    story.append(Spacer(1, 6))

    story.append(Paragraph("Subject Insights", styles["h3"]))
    for s in analysis["subject_stats"]:
        story.append(Paragraph(f"• <b>{_esc(s.name)}</b> — {_esc(s.insight)}", styles["bullet"]))

    story.append(PageBreak())

    # 3. Individual performance
    show_class = bool(analysis.get("show_student_class"))
    story.append(_section_banner("3.  Individual Student Performance Records", styles, page_width))
    story.append(Spacer(1, 6))
    intro = (
        "Students are grouped by Semester 1 GPA. Best and worst subjects include grades; "
        "tied subjects are all listed."
    )
    if show_class:
        intro += " Class shows the student’s source class file."
    story.append(Paragraph(intro, styles["body"]))

    for band_name, students in analysis["bands"].items():
        label = BAND_RANGE_LABELS.get(band_name, band_name)
        tint = BAND_COLORS.get(band_name, SOFT_BG)
        story.append(Spacer(1, 6))
        band_banner = Table(
            [[Paragraph(f"{_esc(label)}  —  {len(students)} student(s)", styles["h3"])]],
            colWidths=[page_width],
        )
        band_banner.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), tint),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("BOX", (0, 0), (-1, -1), 0.4, LINE),
                ]
            )
        )
        story.append(band_banner)
        story.append(Spacer(1, 4))

        if not students:
            story.append(Paragraph("No students in this band.", styles["body"]))
            continue

        if show_class:
            rows = [["#", "ID", "Name", "Class", "GPA", "Best Subject(s)", "Worst Subject(s)"]]
            col_widths = [0.7 * cm, 2.0 * cm, 2.8 * cm, 2.2 * cm, 1.2 * cm, 4.05 * cm, 4.05 * cm]
        else:
            rows = [["#", "ID", "Name", "GPA", "Best Subject(s)", "Worst Subject(s)"]]
            col_widths = [0.8 * cm, 2.2 * cm, 3.4 * cm, 1.4 * cm, 4.6 * cm, 4.6 * cm]

        for i, s in enumerate(students, 1):
            best = (
                ", ".join(f"{sub.name} ({sub.grade_raw})" for sub in s.best_subjects)
                if s.best_subjects
                else "—"
            )
            worst = (
                ", ".join(f"{sub.name} ({sub.grade_raw})" for sub in s.worst_subjects)
                if s.worst_subjects
                else "—"
            )
            if show_class:
                rows.append(
                    [
                        str(i),
                        _p(s.student_id, styles["cell"]),
                        _p(s.name, styles["cell"]),
                        _p(s.class_name or "—", styles["cell"]),
                        f"{s.average_gpa:.2f}",
                        _p(best, styles["cell"]),
                        _p(worst, styles["cell"]),
                    ]
                )
            else:
                rows.append(
                    [
                        str(i),
                        _p(s.student_id, styles["cell"]),
                        _p(s.name, styles["cell"]),
                        f"{s.average_gpa:.2f}",
                        _p(best, styles["cell"]),
                        _p(worst, styles["cell"]),
                    ]
                )
        story.append(_table(rows, col_widths=col_widths))

    story.append(Spacer(1, 12))
    story.append(_section_banner("Targeted Academic Support", styles, page_width, bg=colors.HexColor("#B03A2E")))
    story.append(Spacer(1, 6))
    story.append(
        Paragraph(
            "Students with one or more subjects graded below C6 (D7, E8, F9).",
            styles["body"],
        )
    )
    story.append(Spacer(1, 4))
    support = analysis["support"]
    if not support:
        story.append(Paragraph("No students currently flagged.", styles["body"]))
    else:
        if show_class:
            srows = [["#", "Name", "Class", "GPA", "# &lt; C6", "Subjects Below C6"]]
            for i, item in enumerate(support, 1):
                srows.append(
                    [
                        str(i),
                        _p(item["name"], styles["cell"]),
                        _p(item.get("class_name", "—"), styles["cell"]),
                        f"{item['average_gpa']:.2f}",
                        str(item.get("weak_count", "")),
                        _p(item["subjects_needing_support"], styles["cell"]),
                    ]
                )
            story.append(
                _table(srows, col_widths=[0.7 * cm, 3.2 * cm, 2.4 * cm, 1.3 * cm, 1.5 * cm, 7.9 * cm])
            )
        else:
            srows = [["#", "Name", "GPA", "# &lt; C6", "Subjects Below C6"]]
            for i, item in enumerate(support, 1):
                srows.append(
                    [
                        str(i),
                        _p(item["name"], styles["cell"]),
                        f"{item['average_gpa']:.2f}",
                        str(item.get("weak_count", "")),
                        _p(item["subjects_needing_support"], styles["cell"]),
                    ]
                )
            story.append(
                _table(srows, col_widths=[0.8 * cm, 4.0 * cm, 1.5 * cm, 1.8 * cm, 9.9 * cm])
            )

    story.append(Spacer(1, 10))
    story.append(_section_banner("Critical Targeted Support", styles, page_width, bg=colors.HexColor("#922B21")))
    story.append(Spacer(1, 6))
    story.append(
        Paragraph(
            f"More than {config.CRITICAL_WEAK_SUBJECT_COUNT} subjects below C6 "
            f"or CGPA &lt; {config.CRITICAL_CGPA_THRESHOLD:.1f}.",
            styles["body"],
        )
    )
    story.append(Spacer(1, 4))
    critical = analysis.get("critical_support", [])
    if not critical:
        story.append(Paragraph("No students currently flagged for critical support.", styles["body"]))
    else:
        if show_class:
            crows = [["#", "Name", "Class", "GPA", "# &lt; C6", "Subjects Below C6", "Reason"]]
            for i, item in enumerate(critical, 1):
                crows.append(
                    [
                        str(i),
                        _p(item["name"], styles["cell"]),
                        _p(item.get("class_name", "—"), styles["cell"]),
                        f"{item['average_gpa']:.2f}",
                        str(item.get("weak_count", 0)),
                        _p(item["subjects_needing_support"], styles["cell"]),
                        _p(item["reason"], styles["cell"]),
                    ]
                )
            story.append(
                _table(
                    crows,
                    col_widths=[0.7 * cm, 2.6 * cm, 2.0 * cm, 1.2 * cm, 1.4 * cm, 4.6 * cm, 4.5 * cm],
                )
            )
        else:
            crows = [["#", "Name", "GPA", "# &lt; C6", "Subjects Below C6", "Reason"]]
            for i, item in enumerate(critical, 1):
                crows.append(
                    [
                        str(i),
                        _p(item["name"], styles["cell"]),
                        f"{item['average_gpa']:.2f}",
                        str(item.get("weak_count", 0)),
                        _p(item["subjects_needing_support"], styles["cell"]),
                        _p(item["reason"], styles["cell"]),
                    ]
                )
            story.append(
                _table(
                    crows,
                    col_widths=[0.8 * cm, 3.2 * cm, 1.4 * cm, 1.6 * cm, 5.5 * cm, 4.5 * cm],
                )
            )

    story.append(PageBreak())

    # 4. Recommendations
    story.append(_section_banner("4.  Strategic Recommendations", styles, page_width))
    story.append(Spacer(1, 8))
    rrows = [["#", "Priority", "Theme", "Recommendation"]]
    for i, rec in enumerate(analysis["recommendations"], 1):
        rrows.append(
            [
                str(i),
                rec["priority"],
                _p(rec["theme"], styles["small"]),
                Paragraph(_esc(rec["recommendation"]), styles["small"]),
            ]
        )
    rec_table = _table(rrows, col_widths=[0.8 * cm, 2.0 * cm, 3.2 * cm, 11 * cm])
    priority_styles = []
    for i, rec in enumerate(analysis["recommendations"], start=1):
        fill = PRIORITY_COLORS.get(rec["priority"])
        if fill:
            priority_styles.append(("BACKGROUND", (1, i), (1, i), fill))
            priority_styles.append(("FONTNAME", (1, i), (1, i), "Helvetica-Bold"))
            priority_styles.append(("ALIGN", (1, i), (1, i), "CENTER"))
    if priority_styles:
        rec_table.setStyle(TableStyle(priority_styles))
    story.append(rec_table)

    story.append(Spacer(1, 16))
    story.append(AccentRule(page_width, LINE, 0.8))
    story.append(Spacer(1, 4))
    story.append(
        Paragraph(
            f"{config.SCHOOL_NAME}  ·  Semester 1 Academic Performance Analysis  ·  Confidential",
            styles["footer"],
        )
    )

    doc.build(story, onFirstPage=_header_footer, onLaterPages=_header_footer)
    return output_path
