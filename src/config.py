"""School and analysis configuration for Tema Methodist Day SHS."""

from __future__ import annotations

SCHOOL_NAME = "Tema Methodist Day SHS"
REPORT_TITLE = "Academic Performance Analysis"
SEMESTER_LABEL = "Semester 1"

# GPA performance bands (4.0 scale)
BAND_TOP = ("Top Performers", 3.00, None)       # GPA >= 3.00
BAND_UPPER_MID = ("Upper-Mid Performers", 2.50, 2.99)
BAND_LOWER_MID = ("Lower-Mid Performers", 2.00, 2.49)
BAND_LOW = ("Low Performers", None, 1.99)       # GPA < 2.0

# Targeted support: any subject grade strictly below C6 (D7, E8, F9)
SUPPORT_BELOW_GRADE = "C6"
SUPPORT_SUBJECT_GPA_THRESHOLD = 1.5  # GPA of C6; below this = D7/E8/F9

# Critical targeted support: >4 subjects below C6 OR CGPA < 2.0
CRITICAL_WEAK_SUBJECT_COUNT = 4
CRITICAL_CGPA_THRESHOLD = 2.0

# Brand colours for Excel / PDF
COLOR_PRIMARY = "1B4F72"       # deep navy
COLOR_SECONDARY = "2874A6"     # mid blue
COLOR_ACCENT = "148F77"        # teal
COLOR_HEADER_BG = "1B4F72"
COLOR_HEADER_FG = "FFFFFF"
COLOR_GREEN = "27AE60"
COLOR_RED = "E74C3C"
COLOR_AMBER = "F39C12"
COLOR_LIGHT_GREEN = "D5F5E3"
COLOR_LIGHT_RED = "FADBD8"
COLOR_LIGHT_AMBER = "FCF3CF"
COLOR_LIGHT_BLUE = "D6EAF8"
COLOR_BAND_TOP = "D5F5E3"
COLOR_BAND_UPPER = "D6EAF8"
COLOR_BAND_LOWER = "FCF3CF"
COLOR_BAND_LOW = "FADBD8"
COLOR_SUPPORT = "F5B7B1"
COLOR_CRITICAL = "E74C3C"
COLOR_CRITICAL_ROW = "F1948A"

# Excel column widths / styling
FONT_NAME = "Calibri"
TITLE_FONT_SIZE = 18
HEADER_FONT_SIZE = 12
