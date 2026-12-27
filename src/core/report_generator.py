# Working Memory Trainer
# Copyright (C) 2026 Aria Jafari
# SPDX-License-Identifier: GPL-3.0-only

from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from .paths import FONT_FOLDER

import arabic_reshaper
import jdatetime
from bidi.algorithm import get_display

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT, TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


FONT_PATH = FONT_FOLDER / "Vazirmatn-Regular.ttf"
BOLD_FONT_PATH = FONT_FOLDER / "Vazirmatn-Bold.ttf"

PERSIAN_MONTHS = [
    "فروردین",
    "اردیبهشت",
    "خرداد",
    "تیر",
    "مرداد",
    "شهریور",
    "مهر",
    "آبان",
    "آذر",
    "دی",
    "بهمن",
    "اسفند",
]


def to_persian_digits(value):
    """Convert English digits to Persian digits."""
    translation = str.maketrans(
        "0123456789",
        "۰۱۲۳۴۵۶۷۸۹",
    )
    return str(value).translate(translation)


def format_persian(text):
    """Shape Persian characters and apply RTL display ordering."""
    if text is None:
        return ""

    text = str(text)

    if not text:
        return ""

    reshaped = arabic_reshaper.reshape(text)
    return get_display(reshaped)


def make_persian_paragraph(text, style):
    """Create a properly shaped and right-aligned Persian paragraph."""
    formatted_text = format_persian(text)

    return Paragraph(
        escape(formatted_text),
        style,
    )


def make_table_cell(text, style):
    """Create a formatted table cell."""
    return make_persian_paragraph(text, style)


def generate_session_pdf(
    participant_name,
    num_words,
    results,
    summary,
    *,
    output_path,
):
    """Generate and save a Persian RTL session report to a chosen path."""

    if not FONT_PATH.exists():
        raise FileNotFoundError(
            f"Persian font not found: {FONT_PATH}"
        )

    if not BOLD_FONT_PATH.exists():
        raise FileNotFoundError(
            f"Bold Persian font not found: {BOLD_FONT_PATH}"
        )

    pdf_path = Path(output_path).expanduser().resolve()
    if pdf_path.suffix.lower() != ".pdf":
        pdf_path = pdf_path.with_name(pdf_path.name + ".pdf")
    if not pdf_path.parent.is_dir():
        raise FileNotFoundError(f"Folder not found: {pdf_path.parent}")
    if pdf_path.is_dir():
        raise IsADirectoryError(str(pdf_path))

    # Register fonts.
    if "Vazirmatn" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(
            TTFont("Vazirmatn", str(FONT_PATH))
        )

    if "Vazirmatn-Bold" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(
            TTFont("Vazirmatn-Bold", str(BOLD_FONT_PATH))
        )

    pdfmetrics.registerFontFamily(
        "Vazirmatn",
        normal="Vazirmatn",
        bold="Vazirmatn-Bold",
        italic="Vazirmatn",
        boldItalic="Vazirmatn-Bold",
    )

    timestamp = datetime.now()

    # Convert Gregorian date to Shamsi date.
    shamsi_timestamp = jdatetime.datetime.fromgregorian(
        datetime=timestamp
    )

    persian_month = PERSIAN_MONTHS[
        shamsi_timestamp.month - 1
    ]

    date_text = (
        f"{to_persian_digits(shamsi_timestamp.day)} "
        f"{persian_month} "
        f"{to_persian_digits(shamsi_timestamp.year)}"
    )

    time_text = to_persian_digits(
        timestamp.strftime("%H:%M:%S")
    )

    styles = getSampleStyleSheet()

    # --------------------------------------------------
    # Styles
    # --------------------------------------------------

    title_style = ParagraphStyle(
        "PersianTitle",
        fontName="Vazirmatn-Bold",
        fontSize=18,
        leading=26,
        alignment=TA_RIGHT,
        spaceAfter=14,
    )

    heading_style = ParagraphStyle(
        "PersianHeading",
        fontName="Vazirmatn-Bold",
        fontSize=13,
        leading=20,
        alignment=TA_RIGHT,
        spaceBefore=12,
        spaceAfter=7,
    )

    normal_style = ParagraphStyle(
        "PersianNormal",
        fontName="Vazirmatn",
        fontSize=10,
        leading=17,
        alignment=TA_RIGHT,
    )

    bold_style = ParagraphStyle(
        "PersianBold",
        parent=normal_style,
        fontName="Vazirmatn-Bold",
    )

    centered_style = ParagraphStyle(
        "PersianCentered",
        fontName="Vazirmatn-Bold",
        fontSize=18,
        leading=26,
        alignment=TA_CENTER,
        spaceAfter=14,
    )

    # --------------------------------------------------
    # Document content
    # --------------------------------------------------

    story = []

    # Title
    story.append(
        make_persian_paragraph(
            "نتایج تمرین حافظه فعال",
            title_style,
        )
    )

    # Participant information
    story.append(
        make_persian_paragraph(
            "اطلاعات شرکت کننده",
            heading_style,
        )
    )

    information = [
        (
            make_table_cell(participant_name, normal_style),
            make_table_cell("نام شرکت کننده", bold_style),
        ),
        (
            make_table_cell(date_text, normal_style),
            make_table_cell("تاریخ", bold_style),
        ),
        (
            make_table_cell(time_text, normal_style),
            make_table_cell("ساعت", bold_style),
        ),
        (
            make_table_cell(
                to_persian_digits(num_words),
                normal_style,
            ),
            make_table_cell(
                "تعداد کلمات در هر مرحله",
                bold_style,
            ),
        ),
        (
            make_table_cell(
                to_persian_digits(summary["total_rounds"]),
                normal_style,
            ),
            make_table_cell(
                "تعداد مراحل",
                bold_style,
            ),
        ),
    ]

    info_table = Table(
        information,
        colWidths=[65 * mm, 90 * mm],
        hAlign="RIGHT",
    )

    info_table.setStyle(
        TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), "Vazirmatn"),
            ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ])
    )

    story.append(info_table)
    story.append(Spacer(1, 8 * mm))

    # Session summary
    story.append(
        make_persian_paragraph(
            "خلاصه تست",
            heading_style,
        )
    )

    summary_data = [
        (
            make_table_cell(
                f'{to_persian_digits(summary["total_points"])}'
                f' از '
                f'{to_persian_digits(summary["total_possible"])}',
                normal_style,
            ),
            make_table_cell(
                "امتیاز کل",
                bold_style,
            ),
        ),
        (
            make_table_cell(
                f'{to_persian_digits(summary["perfect_rounds"])}'
                f' از '
                f'{to_persian_digits(summary["total_rounds"])}',
                normal_style,
            ),
            make_table_cell(
                "تعداد پاسخ‌های کامل",
                bold_style,
            ),
        ),
    ]

    summary_table = Table(
        summary_data,
        colWidths=[65 * mm, 90 * mm],
        hAlign="RIGHT",
    )

    summary_table.setStyle(
        TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), "Vazirmatn"),
            ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ])
    )

    story.append(summary_table)
    story.append(Spacer(1, 8 * mm))

    # Round details
    story.append(
        make_persian_paragraph(
            "جزئیات مراحل",
            heading_style,
        )
    )

    for result in results:

        round_number = to_persian_digits(result["round"])

        story.append(
            make_persian_paragraph(
                f"مرحله {round_number}",
                heading_style,
            )
        )

        expected = "، ".join(result["expected_answer"])
        actual = "، ".join(result["user_answer"])

        story.append(
            make_persian_paragraph(
                "پاسخ صحیح:",
                bold_style,
            )
        )

        story.append(
            make_persian_paragraph(
                expected,
                normal_style,
            )
        )

        story.append(Spacer(1, 2 * mm))

        story.append(
            make_persian_paragraph(
                "پاسخ شما:",
                bold_style,
            )
        )

        story.append(
            make_persian_paragraph(
                actual,
                normal_style,
            )
        )

        story.append(Spacer(1, 7 * mm))

    # --------------------------------------------------
    # Build PDF
    # --------------------------------------------------

    document = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
    )

    document.build(story)

    return pdf_path