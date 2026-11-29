"""TripPlanner: finds destinations, builds trips, and evaluates them."""
from dataclasses import dataclass

from models.destination import load_destinations
from models.trip import CostBreakdown, Trip
from services.feasibility_checker import FeasibilityResult, TripFeasibilityChecker
from services.trip_calculator import TripCostCalculator
from utils.calculations import format_pkr
from utils.data_manager import DataError
from utils.validators import ValidationError, validate_destination_type

COST_DISCLAIMER = "All costs are estimates in PKR and are not guaranteed market prices."


@dataclass(frozen=True)
class TripEvaluation:
    """A trip together with its costs and feasibility."""
    trip: Trip
    breakdown: CostBreakdown
    feasibility: FeasibilityResult

    @property
    def is_affordable(self):
        return self.feasibility.is_affordable


class TripPlanner:
    def __init__(self, destinations, calculator=None, checker=None,
                 load_errors=None, disclaimer=COST_DISCLAIMER):
        self._destinations = dict(destinations)       # {lowercase name: Destination}
        self._calculator = calculator or TripCostCalculator()
        self._checker = checker or TripFeasibilityChecker()
        self.load_errors = list(load_errors or [])    # destination records that were skipped
        self.disclaimer = disclaimer

    @classmethod
    def from_data_manager(cls, data_manager):
        raw = data_manager.load_destinations_raw()    # may raise DataError
        destinations, errors = load_destinations(raw)
        if not destinations:
            raise DataError("No valid destinations were found in destinations.json.")
        return cls(destinations, load_errors=errors,
                   disclaimer=raw.get("disclaimer") or COST_DISCLAIMER)

    # ----- destination lookup -----
    def list_destinations(self):
        return list(self._destinations.values())

    def destination_names(self):
        return [d.name for d in self._destinations.values()]

    def find_destination(self, name):
        """Return the Destination or None (no error)."""
        key = " ".join(str(name).split()).lower()
        return self._destinations.get(key)

    def get_destination(self, name):
        text = " ".join(str(name).split()) if name is not None else ""
        if not text:
            raise ValidationError("Destination cannot be empty.")
        destination = self.find_destination(text)
        if destination is None:
            raise ValidationError(
                f"Unknown destination '{text}'. Available: {', '.join(self.destination_names())}.")
        return destination

    def destinations_by_type(self, destination_type):
        destination_type = validate_destination_type(destination_type)
        if destination_type == "Any":
            return self.list_destinations()
        return [d for d in self._destinations.values() if d.category == destination_type]

    # ----- trips -----
    def create_trip(self, budget, travellers, destination_name, departure_city, days, nights,
                    travel_category, transport, accommodation, destination_type="Any"):
        destination = self.get_destination(destination_name)
        return Trip(budget, travellers, destination, departure_city, days, nights,
                    travel_category, transport, accommodation, destination_type)

    def evaluate(self, trip):
        breakdown = self._calculator.calculate(trip)
        feasibility = self._checker.check_trip(trip, breakdown)
        return TripEvaluation(trip, breakdown, feasibility)

    def modify_trip(self, trip, **changes):
        """Return a NEW validated Trip with some values changed. The original is untouched.

        Allowed keys: budget, travellers, destination, departure_city, days, nights,
        travel_category, transport, accommodation, destination_type.
        """
        allowed = {"budget", "travellers", "destination", "departure_city", "days", "nights",
                   "travel_category", "transport", "accommodation", "destination_type"}
        unknown = set(changes) - allowed
        if unknown:
            raise ValidationError(f"Cannot modify: {', '.join(sorted(unknown))}.")
        values = trip.to_dict()
        values.update(changes)
        if "destination" in changes and "destination_type" not in changes:
            values["destination_type"] = "Any"   # a new destination is not tied to the old type
        return self.create_trip(
            budget=values["budget"], travellers=values["travellers"],
            destination_name=values["destination"], departure_city=values["departure_city"],
            days=values["days"], nights=values["nights"],
            travel_category=values["travel_category"], transport=values["transport"],
            accommodation=values["accommodation"], destination_type=values["destination_type"])

    def compare_destinations(self, destination_type, **trip_inputs):
        """Evaluate every destination of a type with the same trip inputs.

        trip_inputs: budget, travellers, departure_city, days, nights,
                     travel_category, transport, accommodation.
        Returns (evaluations sorted by total cost, {destination name: reason skipped}).
        """
        destination_type = validate_destination_type(destination_type)
        evaluations, skipped = [], {}
        for destination in self.destinations_by_type(destination_type):
            try:
                trip = self.create_trip(destination_name=destination.name,
                                        destination_type=destination_type, **trip_inputs)
                evaluations.append(self.evaluate(trip))
            except ValueError as error:      # ValidationError and TripCalculationError
                skipped[destination.name] = str(error)
        evaluations.sort(key=lambda e: (e.breakdown.total, e.trip.destination.name))
        return evaluations, skipped


# ---------------------------------------------------------------------------
# Dynamic modification: propose -> review -> confirm / cancel   (Part 2)
# ---------------------------------------------------------------------------
class PlanSessionError(Exception):
    """Raised when an action does not make sense in the current state (e.g. nothing to confirm)."""


_REVIEW_FIELDS = (("budget", "Budget"), ("travellers", "Travellers"),
                  ("destination", "Destination"), ("departure_city", "Departure city"),
                  ("days", "Days"), ("nights", "Nights"),
                  ("travel_category", "Travel category"), ("transport", "Transportation"),
                  ("accommodation", "Accommodation"))


def _display_value(field, value):
    return format_pkr(value) if field == "budget" else str(value)


@dataclass(frozen=True)
class TripChangeReview:
    """Pending plan compared with the confirmed plan (previous is None for a first plan)."""
    previous: object            # TripEvaluation or None
    proposed: TripEvaluation
    changes: tuple              # (label, old text, new text) for every changed field

    @property
    def is_new_plan(self):
        return self.previous is None

    @property
    def has_changes(self):
        return bool(self.changes)


class TripPlanSession:
    """Keeps the CONFIRMED plan safe while the user experiments with a PENDING plan.

    Only confirm() replaces the confirmed plan. cancel() (or simply never confirming)
    leaves the confirmed plan exactly as it was.
    """

    def __init__(self, planner, confirmed=None, on_confirm=None):
        self._planner = planner
        self._confirmed = confirmed
        self._pending = None
        self._on_confirm = on_confirm      # optional hook, used for saving in a later part

    @property
    def confirmed(self):
        return self._confirmed

    @property
    def pending(self):
        return self._pending

    @property
    def has_pending(self):
        return self._pending is not None

    @property
    def working(self):
        """The plan changes are based on: the pending plan if there is one, else the confirmed one."""
        return self._pending or self._confirmed

    def propose_trip(self, trip):
        """Start a pending plan from a brand-new Trip."""
        self._pending = self._planner.evaluate(trip)
        return self._pending

    def propose_changes(self, **changes):
        """Apply changes on top of the working plan. Invalid changes raise and leave state as is."""
        base = self.working
        if base is None:
            raise PlanSessionError("There is no plan to modify. Plan a trip first.")
        new_trip = self._planner.modify_trip(base.trip, **changes)
        self._pending = self._planner.evaluate(new_trip)
        return self._pending

    def review(self):
        if self._pending is None:
            raise PlanSessionError("There are no pending changes to review.")
        new = self._pending.trip.to_dict()
        old = self._confirmed.trip.to_dict() if self._confirmed else None
        changes = []
        for field, label in _REVIEW_FIELDS:
            if old is None:
                changes.append((label, "-", _display_value(field, new[field])))
            elif old[field] != new[field]:
                changes.append((label, _display_value(field, old[field]),
                                _display_value(field, new[field])))
        return TripChangeReview(self._confirmed, self._pending, tuple(changes))

    def confirm(self):
        if self._pending is None:
            raise PlanSessionError("There is nothing to confirm.")
        self._confirmed, self._pending = self._pending, None
        if self._on_confirm is not None:
            self._on_confirm(self._confirmed)
        return self._confirmed

    def cancel(self):
        """Discard pending changes. Returns True if something was discarded."""
        had_pending = self._pending is not None
        self._pending = None
        return had_pending
