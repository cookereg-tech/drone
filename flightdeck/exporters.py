"""CSV and PDF export of the flight log."""

import csv
from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

from .database import format_minutes

CSV_COLUMNS = [
    ("flight_date", "Date"),
    ("flight_time", "Time"),
    ("location", "Location"),
    ("aircraft_name", "Aircraft"),
    ("battery_name", "Battery"),
    ("duration_min", "Duration (min)"),
    ("max_altitude_m", "Max altitude (m)"),
    ("weather", "Weather"),
    ("purpose", "Purpose"),
    ("notes", "Notes"),
]


def export_csv(flights: list[dict], path: Path | str) -> int:
    """Write the full flight log to CSV. Returns the number of rows written."""
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.writer(fh)
        writer.writerow([label for _, label in CSV_COLUMNS])
        for f in flights:
            writer.writerow([f.get(key) if f.get(key) is not None else "" for key, _ in CSV_COLUMNS])
    return len(flights)


def export_pdf(flights: list[dict], path: Path | str,
               date_from: str, date_to: str, operator: str = "") -> int:
    """Formatted compliance-style PDF report for the given date range."""
    doc = SimpleDocTemplate(
        str(path), pagesize=landscape(A4),
        leftMargin=14 * mm, rightMargin=14 * mm,
        topMargin=14 * mm, bottomMargin=14 * mm,
        title="FlightDeck Flight Log Report",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("Title2", parent=styles["Title"], fontSize=18, spaceAfter=2)
    meta_style = ParagraphStyle("Meta", parent=styles["Normal"], fontSize=9,
                                textColor=colors.HexColor("#555555"))
    cell_style = ParagraphStyle("Cell", parent=styles["Normal"], fontSize=8, leading=10)

    total_minutes = sum(f["duration_min"] or 0 for f in flights)
    story = [
        Paragraph("FlightDeck — Drone Flight Log Report", title_style),
        Paragraph(
            f"Period: {date_from} to {date_to} &nbsp;&nbsp;•&nbsp;&nbsp; "
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
            + (f" &nbsp;&nbsp;•&nbsp;&nbsp; Operator: {operator}" if operator else ""),
            meta_style,
        ),
        Spacer(1, 6 * mm),
    ]

    # Summary header block
    summary = [
        ["Total flights", str(len(flights)),
         "Total flight time", format_minutes(total_minutes),
         "Aircraft used", str(len({f["aircraft_name"] for f in flights if f["aircraft_name"]}))],
    ]
    summary_table = Table(summary, colWidths=[32 * mm, 22 * mm, 32 * mm, 24 * mm, 30 * mm, 22 * mm])
    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#eef3fb")),
        ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#9bb6d8")),
        ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#c4d3e8")),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("FONTNAME", (1, 0), (1, 0), "Helvetica-Bold"),
        ("FONTNAME", (3, 0), (3, 0), "Helvetica-Bold"),
        ("FONTNAME", (5, 0), (5, 0), "Helvetica-Bold"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 6 * mm))

    headers = ["Date", "Time", "Location", "Aircraft", "Battery",
               "Duration", "Max alt (m)", "Weather", "Purpose", "Notes"]
    rows: list[list] = [headers]
    for f in flights:
        rows.append([
            f["flight_date"], f["flight_time"] or "",
            Paragraph(f["location"] or "", cell_style),
            Paragraph(f["aircraft_name"] or "—", cell_style),
            Paragraph(f["battery_name"] or "—", cell_style),
            format_minutes(f["duration_min"] or 0),
            f"{f['max_altitude_m']:.0f}" if f["max_altitude_m"] else "—",
            Paragraph(f["weather"] or "", cell_style),
            f["purpose"] or "",
            Paragraph(f["notes"] or "", cell_style),
        ])
    if len(rows) == 1:
        rows.append(["No flights in this period", "", "", "", "", "", "", "", "", ""])

    table = Table(
        rows, repeatRows=1,
        colWidths=[20 * mm, 13 * mm, 42 * mm, 30 * mm, 26 * mm,
                   18 * mm, 19 * mm, 36 * mm, 24 * mm, None],
    )
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2d4a73")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#b8c4d4")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f6fa")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(table)

    def footer(canvas, _doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.HexColor("#777777"))
        canvas.drawString(14 * mm, 8 * mm, "Generated by FlightDeck — Drone Flight Logbook")
        canvas.drawRightString(landscape(A4)[0] - 14 * mm, 8 * mm, f"Page {canvas.getPageNumber()}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return len(flights)
