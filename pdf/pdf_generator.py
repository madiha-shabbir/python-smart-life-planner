"""PDFReportGenerator: draws trip and monthly-budget reports with reportlab.

This module only DRAWS. It receives plain dictionaries (built by services/report_generator.py)
and never calculates costs itself, so the PDF always shows the application's own numbers.
"""
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas
from reportlab.platypus import (KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

from utils.calculations import format_pkr
from utils.validators import ValidationError, validate_developer_config

PRIMARY = colors.HexColor("#0B5D4B")      # dark green
LIGHT = colors.HexColor("#E8F3EF")
GRID = colors.HexColor("#B8C9C3")
WARN = colors.HexColor("#B3261E")
OK = colors.HexColor("#1B7A3E")

PAGE_WIDTH, _ = A4
CONTENT_WIDTH = PAGE_WIDTH - 4 * cm       # 2 cm margin on each side

TRIP_REQUIRED = ("report_id", "generated_on", "destination", "region", "departure_city",
                 "travellers", "days", "nights", "transport", "accommodation", "costs",
                 "total_cost", "cost_per_person", "budget", "remaining", "shortage",
                 "status", "itinerary")
BUDGET_REQUIRED = ("report_id", "generated_on", "month", "budget_type", "total_available",
                   "categories", "total_planned", "total_actual", "remaining_balance",
                   "savings", "savings_percentage", "unallocated", "overspent_categories")


class PDFGenerationError(Exception):
    """Raised when a PDF cannot be created (bad data, bad developer info, file problems)."""


class _FooterCanvas(canvas.Canvas):
    """Canvas that draws the developer footer and 'Page X of Y' on EVERY page."""

    def __init__(self, *args, developer=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._developer = developer or {}
        self._saved_pages = []

    def showPage(self):                      # remember each page, draw footers at save() time
        self._saved_pages.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._saved_pages)
        for state in self._saved_pages:
            self.__dict__.update(state)
            self._draw_footer(total)
            super().showPage()
        super().save()

    def _draw_footer(self, total_pages):
        dev = self._developer
        self.saveState()
        self.setStrokeColor(GRID)
        self.setLineWidth(0.6)
        self.line(2 * cm, 1.9 * cm, PAGE_WIDTH - 2 * cm, 1.9 * cm)
        self.setFillColor(colors.HexColor("#444444"))
        self.setFont("Helvetica-Bold", 8)
        self.drawString(2 * cm, 1.45 * cm, f"Developer: {dev.get('developer_name', '')}")
        self.setFont("Helvetica", 8)
        self.drawString(2 * cm, 1.05 * cm, f"GitHub: {dev.get('github_username', '')}   |   "
                                           f"Email: {dev.get('email', '')}")
        self.drawRightString(PAGE_WIDTH - 2 * cm, 1.45 * cm,
                             f"Page {self._pageNumber} of {total_pages}")
        self.drawRightString(PAGE_WIDTH - 2 * cm, 1.05 * cm, "Smart Life Planner")
        self.restoreState()


class PDFReportGenerator:
    def __init__(self, developer):
        try:
            self._developer = validate_developer_config(developer)
        except ValidationError as error:
            raise PDFGenerationError(f"Developer information is missing or invalid: {error}") from None
        base = getSampleStyleSheet()
        self._brand = ParagraphStyle("Brand", parent=base["Title"], fontSize=24, textColor=PRIMARY,
                                     spaceAfter=0, leading=28, alignment=0)
        self._title = ParagraphStyle("ReportTitle", parent=base["Heading1"], fontSize=17,
                                     textColor=colors.HexColor("#222222"), spaceBefore=2, spaceAfter=8)
        self._section = ParagraphStyle("Section", parent=base["Heading2"], fontSize=12.5,
                                       textColor=PRIMARY, spaceBefore=14, spaceAfter=5,
                                       keepWithNext=1)
        self._day = ParagraphStyle("Day", parent=base["Heading3"], fontSize=10.5,
                                   textColor=colors.HexColor("#222222"), spaceBefore=8, spaceAfter=2)
        self._body = ParagraphStyle("Body", parent=base["BodyText"], fontSize=9.5, leading=13)
        self._cell = ParagraphStyle("Cell", parent=self._body, fontSize=9, leading=11.5)
        self._note = ParagraphStyle("Note", parent=self._body, fontSize=8, leading=10.5,
                                    textColor=colors.HexColor("#555555"))
        self._bullet = ParagraphStyle("Bullet", parent=self._body, leftIndent=14, bulletIndent=4,
                                      spaceAfter=1)

    # ------------------------------------------------------------------ public API
    def create_trip_pdf(self, report, output_path):
        self._require(report, TRIP_REQUIRED, "trip report")
        story = self._heading("Pakistan Trip Plan", report)
        story += self._trip_details(report)
        story += self._cost_table(report)
        story += self._budget_summary(report)
        story += self._itinerary(report)
        story.append(Spacer(1, 10))
        story.append(Paragraph(escape(report.get("disclaimer") or
                                      "All costs are estimates in PKR and are not guaranteed "
                                      "market prices."), self._note))
        self._build(output_path, story, f"Pakistan Trip Plan {report['report_id']}")
        return Path(output_path)

    def create_budget_pdf(self, report, output_path):
        self._require(report, BUDGET_REQUIRED, "monthly budget report")
        story = self._heading("Monthly Financial Report", report)
        story += self._budget_details(report)
        story += self._category_table(report)
        story += self._budget_totals(report)
        story += self._overspending(report)
        story += self._expense_table(report)
        self._build(output_path, story, f"Monthly Financial Report {report['report_id']}")
        return Path(output_path)

    # --------------------------------------------------------------------- helpers
    @staticmethod
    def _require(report, keys, label):
        if not isinstance(report, dict):
            raise PDFGenerationError(f"The {label} data is not valid.")
        missing = [k for k in keys if k not in report or report[k] is None]
        if missing:
            raise PDFGenerationError(f"The {label} data is missing: {', '.join(missing)}.")

    def _p(self, text, style=None):
        return Paragraph(escape(str(text)), style or self._cell)

    def _heading(self, title, report):
        meta = Table([[self._p("Report ID", self._cell), self._p(report["report_id"])],
                      [self._p("Generated on", self._cell), self._p(report["generated_on"])]],
                     colWidths=[3.2 * cm, CONTENT_WIDTH - 3.2 * cm])
        meta.setStyle(TableStyle([("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                                  ("TOPPADDING", (0, 0), (-1, -1), 1),
                                  ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
                                  ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
        return [Paragraph("Smart Life Planner", self._brand),
                Paragraph(escape(title), self._title), meta]

    def _key_value_table(self, rows):
        """rows: (label, value) pairs; a value may already be a Paragraph."""
        data = [[self._p(label), value if hasattr(value, "wrap") else self._p(value)]
                for label, value in rows]
        table = Table(data, colWidths=[6 * cm, CONTENT_WIDTH - 6 * cm])
        style = [("GRID", (0, 0), (-1, -1), 0.5, GRID),
                 ("BACKGROUND", (0, 0), (0, -1), LIGHT),
                 ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                 ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
        table.setStyle(TableStyle(style))
        return table

    def _money_table(self, header, rows, widths, total_rows=(), red_rows=(), money_cols=(1,)):
        """rows: list of lists; cells in money_cols are right aligned."""
        data = [[self._p(h, ParagraphStyle("H", parent=self._cell, textColor=colors.white,
                                           fontName="Helvetica-Bold",
                                           alignment=2 if c in money_cols else 0))
                 for c, h in enumerate(header)]]
        for r, row in enumerate(rows):
            line = []
            for c, value in enumerate(row):
                style = ParagraphStyle("R", parent=self._cell,
                                       alignment=2 if c in money_cols else 0,
                                       fontName="Helvetica-Bold" if r in total_rows else "Helvetica",
                                       textColor=WARN if r in red_rows else colors.black)
                line.append(Paragraph(escape(str(value)), style))
            data.append(line)
        table = Table(data, colWidths=widths, repeatRows=1)
        style = [("BACKGROUND", (0, 0), (-1, 0), PRIMARY), ("GRID", (0, 0), (-1, -1), 0.5, GRID),
                 ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                 ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
        for r in total_rows:
            style.append(("BACKGROUND", (0, r + 1), (-1, r + 1), LIGHT))
        table.setStyle(TableStyle(style))
        return table

    def _build(self, output_path, story, title):
        path = Path(output_path)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            handle = open(path, "xb")           # 'x' = fail instead of overwriting an existing file
        except FileExistsError:
            raise
        except OSError as error:
            raise PDFGenerationError(f"Cannot create the PDF file: {error}") from None
        try:
            with handle:
                doc = SimpleDocTemplate(handle, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                                        topMargin=1.8 * cm, bottomMargin=2.5 * cm, title=title,
                                        author=self._developer["developer_name"],
                                        pageCompression=0)   # uncompressed, so text can be verified
                developer = self._developer
                doc.build(story, canvasmaker=lambda *a, **k: _FooterCanvas(*a, developer=developer, **k))
        except Exception as error:               # reportlab can raise many kinds of errors
            path.unlink(missing_ok=True)         # never leave a half-written PDF behind
            raise PDFGenerationError(f"PDF generation failed: {error}") from None

    # ------------------------------------------------------------------- trip parts
    def _trip_details(self, r):
        rows = [("Destination", f"{r['destination']} ({r['region']}"
                                f"{', ' + r['category'] if r.get('category') else ''})"),
                ("Departure city", r["departure_city"]),
                ("Travellers", r["travellers"]),
                ("Days", r["days"]),
                ("Nights", r["nights"]),
                ("Travel category", r.get("travel_category", "-")),
                ("Transportation preference", r["transport"]),
                ("Accommodation preference", r["accommodation"]),
                ("Rooms required", r["rooms"] if r.get("rooms") and r["nights"] > 0
                 else "None (no overnight stay)")]
        return [Paragraph("Trip Details", self._section), self._key_value_table(rows)]

    def _cost_table(self, r):
        rows = [[label, format_pkr(amount)] for label, amount in r["costs"]]
        rows.append(["Total estimated cost", format_pkr(r["total_cost"])])
        rows.append(["Cost per person", format_pkr(r["cost_per_person"])])
        table = self._money_table(["Cost item", "Amount"], rows,
                                  [CONTENT_WIDTH - 5 * cm, 5 * cm],
                                  total_rows=(len(rows) - 2, len(rows) - 1))
        return [Paragraph("Cost Breakdown", self._section), table]

    def _budget_summary(self, r):
        over = r["shortage"] > 0
        colour = WARN if r["status"] == "Over Budget" else OK
        status = Paragraph(f"<b>{escape(r['status'])}</b>",
                           ParagraphStyle("Status", parent=self._cell, textColor=colour))
        rows = [("Available budget", format_pkr(r["budget"])),
                ("Total estimated cost", format_pkr(r["total_cost"])),
                ("Shortage" if over else "Remaining balance",
                 format_pkr(r["shortage"] if over else r["remaining"])),
                ("Feasibility status", status)]
        return [Paragraph("Budget Summary", self._section), self._key_value_table(rows)]

    def _itinerary(self, r):
        story = []
        for index, day in enumerate(r["itinerary"]):
            block = []
            if index == 0:                      # keep the heading together with Day 1
                block.append(Paragraph("Day-wise Itinerary", self._section))
            block.append(Paragraph(f"Day {day['day']}: {escape(day['title'])}", self._day))
            block += [Paragraph(escape(item), self._bullet, bulletText="\u2022") for item in day["items"]]
            story.append(KeepTogether(block))
        return story

    # ----------------------------------------------------------------- budget parts
    def _budget_details(self, r):
        rows = [("Budget month", r["month"]), ("Report date", r["generated_on"]),
                ("Budget type", r["budget_type"]),
                ("Total available amount", format_pkr(r["total_available"]))]
        return [Paragraph("Budget Details", self._section), self._key_value_table(rows)]

    def _category_table(self, r):
        rows, red = [], []
        for index, c in enumerate(r["categories"]):
            rows.append([c["name"], format_pkr(c["planned"]), format_pkr(c["actual"]),
                         format_pkr(c["difference"]), "Over" if c["overspent"] else "OK"])
            if c["overspent"]:
                red.append(index)
        rows.append(["TOTAL", format_pkr(r["total_planned"]), format_pkr(r["total_actual"]),
                     format_pkr(r["total_planned"] - r["total_actual"]), ""])
        widths = [5.6 * cm, 3.2 * cm, 3.2 * cm, 3.4 * cm, CONTENT_WIDTH - 15.4 * cm]
        table = self._money_table(["Category", "Planned", "Actual", "Difference", "Status"], rows,
                                  widths, total_rows=(len(rows) - 1,), red_rows=red,
                                  money_cols=(1, 2, 3))
        return [Paragraph("Category-wise Planned vs Actual", self._section), table,
                Paragraph("Difference = planned amount - actual amount (negative means overspent).",
                          self._note)]

    def _budget_totals(self, r):
        rows = [("Total planned", format_pkr(r["total_planned"])),
                ("Total actual", format_pkr(r["total_actual"])),
                ("Remaining balance", format_pkr(r["remaining_balance"])),
                ("Savings", format_pkr(r["savings"])),
                ("Savings percentage", f"{r['savings_percentage']:.2f}%"),
                ("Unallocated amount (not planned)", format_pkr(r["unallocated"]))]
        if r.get("planned_excess", 0) > 0:
            rows.append(("Planned amounts exceed budget by", format_pkr(r["planned_excess"])))
        return [Paragraph("Financial Summary", self._section), self._key_value_table(rows)]

    def _overspending(self, r):
        story = [Paragraph("Overspending", self._section)]
        names = r["overspent_categories"]
        if names:
            story.append(Paragraph("Categories over their planned amount: " +
                                   escape(", ".join(names)) + ".", self._body))
        else:
            story.append(Paragraph("No category is over its planned amount.", self._body))
        if r.get("overall_overspent"):
            story.append(Paragraph(f"<b>Overall overspending:</b> total spending exceeds the "
                                   f"monthly amount by {format_pkr(r.get('overspent_amount', 0))}.",
                                   self._body))
        else:
            story.append(Paragraph("Total spending is within the monthly amount.", self._body))
        return story

    def _expense_table(self, r):
        expenses = r.get("expenses") or []
        story = [Paragraph("Expense Records", self._section)]
        if not expenses:
            story.append(Paragraph("No expenses were recorded for this month.", self._body))
            return story
        rows = [[e["expense_id"], e["date"], e["category"], e["description"], format_pkr(e["amount"])]
                for e in expenses]
        widths = [1.8 * cm, 2.4 * cm, 4.2 * cm, CONTENT_WIDTH - 12.4 * cm, 4 * cm]
        story.append(self._money_table(["ID", "Date", "Category", "Description", "Amount"], rows,
                                       widths, money_cols=(4,)))
        return story
