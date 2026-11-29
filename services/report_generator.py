"""ReportGenerator: turns confirmed plans/budgets into report data, then into PDF files.

Rules enforced here:
  * a PDF is created ONLY after the caller says the plan/budget was reviewed and confirmed;
  * a report file is never overwritten (every report gets a unique ID and file name);
  * every PDF is recorded in data/reports_index.json so it can be listed later.
"""
from dataclasses import dataclass
from datetime import datetime

from models.budget import Budget
from pdf.pdf_generator import PDFGenerationError, PDFReportGenerator
from services.itinerary_generator import ItineraryGenerator
from services.trip_planner import COST_DISCLAIMER, TripEvaluation
from utils.calculations import format_pkr
from utils.data_manager import DataError, developer_is_placeholder, generate_id

MAX_ID_ATTEMPTS = 10
TRIP_PREFIX = "TRIP"
BUDGET_PREFIX = "BUDGET"


class ReportError(Exception):
    """Raised when a report cannot be created. The message is safe to show to the user."""


@dataclass(frozen=True)
class ReportResult:
    report_id: str
    report_type: str          # "trip" or "budget"
    title: str
    generated_on: str
    file_name: str
    path: object              # pathlib.Path of the PDF
    index_saved: bool         # False if the report history file could not be updated
    placeholder_developer: bool = False   # True if the footer still shows the template values


class ReportGenerator:
    def __init__(self, data_manager, itinerary_generator=None, pdf_factory=PDFReportGenerator,
                 clock=datetime.now, id_factory=generate_id, disclaimer=COST_DISCLAIMER):
        self._dm = data_manager
        self._itinerary = itinerary_generator or ItineraryGenerator()
        self._pdf_factory = pdf_factory
        self._clock = clock
        self._id_factory = id_factory
        self._disclaimer = disclaimer

    # ------------------------------------------------------------ report data
    def trip_report_data(self, evaluation, report_id, generated_on):
        """Everything the trip PDF shows, taken straight from the application's calculations."""
        trip, cost, result = evaluation.trip, evaluation.breakdown, evaluation.feasibility
        dest = trip.destination
        return {
            "report_type": "trip", "report_id": report_id, "generated_on": generated_on,
            "destination": dest.name, "region": dest.region, "category": dest.category,
            "departure_city": trip.departure_city, "travellers": trip.travellers,
            "days": trip.days, "nights": trip.nights, "travel_category": trip.travel_category,
            "transport": trip.transport, "accommodation": trip.accommodation,
            "rooms": cost.rooms,
            "costs": [(label, amount) for label, amount in cost.line_items()],
            "total_cost": cost.total, "cost_per_person": cost.cost_per_person,
            "budget": result.budget, "remaining": result.remaining, "shortage": result.shortage,
            "status": result.status,
            "itinerary": [day.to_dict() for day in self._itinerary.generate(trip)],
            "disclaimer": self._disclaimer,
        }

    def budget_report_data(self, budget, report_id, generated_on):
        s = budget.summary()
        return {
            "report_type": "budget", "report_id": report_id, "generated_on": generated_on,
            "month": budget.month, "budget_type": budget.budget_type,
            "total_available": s.total_available,
            "categories": [{"name": r.name, "planned": r.planned, "actual": r.actual,
                            "difference": r.difference, "overspent": r.overspent}
                           for r in budget.category_summaries()],
            "total_planned": s.total_planned, "total_actual": s.total_actual,
            "remaining_balance": s.remaining_balance, "savings": s.savings,
            "savings_percentage": s.savings_percentage, "unallocated": s.unallocated,
            "planned_excess": s.planned_excess,
            "overall_overspent": s.overall_overspent, "overspent_amount": s.overspent_amount,
            "overspent_categories": [r.name for r in s.overspent_categories],
            "expenses": [e.to_dict() for e in budget.expenses()],
        }

    @staticmethod
    def summarize_trip(evaluation):
        trip, cost = evaluation.trip, evaluation.breakdown
        return (f"{trip.destination.name}: {trip.travellers} traveller(s), "
                f"{trip.days} day(s)/{trip.nights} night(s), total {format_pkr(cost.total)} "
                f"({evaluation.feasibility.status})")

    @staticmethod
    def summarize_budget(budget):
        s = budget.summary()
        return (f"{budget.budget_type} {budget.month}: planned {format_pkr(s.total_planned)}, "
                f"actual {format_pkr(s.total_actual)}, savings {format_pkr(s.savings)} "
                f"({s.savings_percentage:.2f}%)")

    # ------------------------------------------------------------ public API
    def generate_trip_report(self, evaluation, confirmed=False):
        if not confirmed:
            raise ReportError("The trip plan must be reviewed and confirmed before a PDF "
                              "report can be generated.")
        if not isinstance(evaluation, TripEvaluation):
            raise ReportError("There is no valid trip plan to create a report for.")
        return self._generate(
            "trip", TRIP_PREFIX, "Pakistan Trip Plan", self.summarize_trip(evaluation),
            build=lambda rid, when: self.trip_report_data(evaluation, rid, when),
            render=lambda pdf, data, path: pdf.create_trip_pdf(data, path))

    def generate_budget_report(self, budget, confirmed=False):
        if not confirmed:
            raise ReportError("The monthly budget must be reviewed and confirmed before a PDF "
                              "report can be generated.")
        if not isinstance(budget, Budget):
            raise ReportError("There is no valid monthly budget to create a report for.")
        return self._generate(
            "budget", BUDGET_PREFIX, "Monthly Financial Report", self.summarize_budget(budget),
            build=lambda rid, when: self.budget_report_data(budget, rid, when),
            render=lambda pdf, data, path: pdf.create_budget_pdf(data, path))

    def list_reports(self):
        """Saved report references, newest first, each with an 'exists' flag for its PDF file."""
        reports = []
        for ref in self._dm.load_report_index():
            if not ref.get("report_id"):
                continue
            entry = dict(ref)
            file_name = str(ref.get("file_name", ""))
            entry["exists"] = bool(file_name) and self._dm.report_path(file_name).is_file()
            reports.append(entry)
        reports.sort(key=lambda r: str(r.get("generated_on", "")), reverse=True)
        return reports

    def report_file(self, file_name):
        """Full path of a saved report's PDF file."""
        return self._dm.report_path(file_name)

    # --------------------------------------------------------------- internals
    def _make_pdf_generator(self):
        """Returns (pdf generator, developer info). Missing/invalid developer info stops the report."""
        try:
            developer = self._dm.load_developer_config()
            return self._pdf_factory(developer), developer
        except (DataError, PDFGenerationError) as error:
            raise ReportError(f"{str(error).rstrip('.')}. Please fix config/developer.json "
                              f"and try again.") from None

    def _generate(self, kind, prefix, title, summary, build, render):
        pdf, developer = self._make_pdf_generator()
        try:
            reports_dir = self._dm.ensure_reports_dir()
        except OSError as error:
            raise ReportError(f"The reports folder could not be created: {error}") from None

        now = self._clock()
        generated_on = now.strftime("%Y-%m-%d %H:%M")
        for _ in range(MAX_ID_ATTEMPTS):
            report_id = self._id_factory(prefix, now)
            file_name = f"{kind}_report_{report_id}.pdf"
            path = reports_dir / file_name
            if path.exists():                       # never reuse a name that is already taken
                continue
            try:
                render(pdf, build(report_id, generated_on), path)
            except FileExistsError:                 # someone created it a moment ago: try a new ID
                continue
            except PDFGenerationError as error:
                raise ReportError(str(error)) from None
            reference = {"report_id": report_id, "report_type": kind, "title": title,
                         "file_name": file_name, "generated_on": generated_on,
                         "summary": summary}
            saved = self._dm.add_report_reference(reference)
            return ReportResult(report_id, kind, title, generated_on, file_name, path, saved,
                                developer_is_placeholder(developer))
        raise ReportError("Could not find an unused report file name. Please try again.")
