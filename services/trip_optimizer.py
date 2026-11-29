"""TripOptimizer: finds REAL alternatives for a trip that is over budget.

Nothing here is hardcoded. Every alternative is a new Trip that is recalculated with the
normal TripCostCalculator and checked by TripFeasibilityChecker (through TripPlanner.evaluate).
An alternative is only recommended when its complete recalculated cost fits the budget.
"""
from dataclasses import dataclass, field, replace

from services.trip_planner import TripEvaluation, TripPlanner
from utils.calculations import format_pkr, round_money
from utils.validators import ACCOMMODATION_TYPES, TRANSPORT_TYPES, TRAVEL_CATEGORIES

# Kinds of alternatives
REDUCE_TRAVELLERS = "Reduce travellers"
REDUCE_DURATION = "Reduce duration"
CHANGE_DESTINATION = "Change destination"
ADJUST_TRANSPORT = "Adjust transportation"
ADJUST_ACCOMMODATION = "Adjust accommodation"
ADJUST_BOTH = "Adjust transportation and accommodation"
ADJUST_CATEGORY = "Change travel category"

# Ranking weights (they add up to 1.0). See rank().
WEIGHTS = {
    "travellers": 0.30,     # how many of the original travellers still go
    "days": 0.25,           # how many of the original days are kept
    "destination": 0.20,    # same destination > same category > anything else
    "affordability": 0.15,  # how much cheaper than the original plan
    "remaining": 0.10,      # money left over, as a share of the budget
}

_TRACKED = (("travellers", "travellers"), ("days", "days"), ("nights", "nights"),
            ("destination", "destination"), ("transport", "transport"),
            ("accommodation", "accommodation"), ("travel_category", "category"),
            ("budget", "budget"))


@dataclass(frozen=True)
class Alternative:
    """One recalculated plan that fits the budget."""
    kind: str
    description: str
    evaluation: TripEvaluation
    changes: tuple = ()          # ((label, old, new), ...)
    score: float = 0.0

    @property
    def trip(self):
        return self.evaluation.trip

    @property
    def total(self):
        return self.evaluation.breakdown.total

    @property
    def remaining(self):
        return self.evaluation.feasibility.remaining


@dataclass(frozen=True)
class BudgetIncrease:
    """What the user would have to pay to keep the plan exactly as it is."""
    current_budget: float
    minimum_required: float
    additional_needed: float
    verified: bool               # True when re-evaluating at minimum_required gave "Exactly Within Budget"


@dataclass
class OptimizationReport:
    original: TripEvaluation
    budget_increase: BudgetIncrease = None
    alternatives: list = field(default_factory=list)   # ranked, best first
    notes: list = field(default_factory=list)          # explanations when a strategy finds nothing

    @property
    def is_needed(self):
        return not self.original.is_affordable

    def by_kind(self, kind):
        return [a for a in self.alternatives if a.kind == kind]


class TripOptimizer:
    def __init__(self, planner):
        if not isinstance(planner, TripPlanner):
            raise TypeError("TripOptimizer needs a TripPlanner.")
        self._planner = planner

    # ------------------------------------------------------------------ helpers
    def _try(self, trip, **changes):
        """Recalculate `trip` with changes. Returns a TripEvaluation or None if it is not possible."""
        try:
            return self._planner.evaluate(self._planner.modify_trip(trip, **changes))
        except ValueError:      # ValidationError and TripCalculationError are both ValueErrors
            return None

    @staticmethod
    def _describe_changes(old_trip, new_trip):
        old, new = old_trip.to_dict(), new_trip.to_dict()
        return tuple((label, str(old[key]), str(new[key]))
                     for key, label in _TRACKED if old[key] != new[key])

    def _make(self, kind, description, original, evaluation):
        return Alternative(kind, description, evaluation,
                           self._describe_changes(original.trip, evaluation.trip))

    # ------------------------------------------------------- 1. increase budget
    def budget_increase(self, evaluation):
        trip, total = evaluation.trip, evaluation.breakdown.total
        additional = round_money(max(0.0, total - trip.budget))
        check = self._try(trip, budget=total)
        verified = bool(check and check.feasibility.status == "Exactly Within Budget")
        return BudgetIncrease(trip.budget, total, additional, verified)

    # ----------------------------------------------------- 2. reduce travellers
    def reduce_travellers(self, evaluation):
        """Largest group (smaller than now) whose full recalculated cost fits."""
        trip = evaluation.trip
        for count in range(trip.travellers - 1, 0, -1):
            result = self._try(trip, travellers=count)
            if result and result.is_affordable:
                return [self._make(REDUCE_TRAVELLERS,
                                   f"Reduce travellers from {trip.travellers} to {count}",
                                   evaluation, result)]
        return []

    # ------------------------------------------------------- 3. reduce duration
    def reduce_duration(self, evaluation):
        """Longest trip (most days, then most nights) that is shorter than now and fits."""
        trip = evaluation.trip
        for days in range(trip.days, 0, -1):
            for nights in range(min(trip.nights, days), -1, -1):
                if (days, nights) == (trip.days, trip.nights):
                    continue
                result = self._try(trip, days=days, nights=nights)
                if result and result.is_affordable:
                    return [self._make(REDUCE_DURATION,
                                       f"Shorten the trip from {trip.days} day(s)/{trip.nights} night(s) "
                                       f"to {days} day(s)/{nights} night(s)", evaluation, result)]
        return []

    # ----------------------------------------------------- 4. change destination
    def change_destination(self, evaluation):
        """Every other destination that fits with all other settings kept."""
        trip = evaluation.trip
        found = []
        for destination in self._planner.list_destinations():
            if destination.name == trip.destination.name:
                continue
            result = self._try(trip, destination=destination.name)
            if result and result.is_affordable:
                found.append(self._make(CHANGE_DESTINATION,
                                        f"Go to {destination.name} instead of {trip.destination.name}",
                                        evaluation, result))
        return found

    # ------------------------------------------- 5 & 6. transport / accommodation
    def adjust_preferences(self, evaluation):
        """Other transport types, other accommodation types, and both together."""
        trip = evaluation.trip
        found = []
        transports = [t for t in TRANSPORT_TYPES if t != trip.transport]
        stays = [a for a in ACCOMMODATION_TYPES if a != trip.accommodation]

        for transport in transports:
            result = self._try(trip, transport=transport)
            if result and result.is_affordable:
                found.append(self._make(ADJUST_TRANSPORT,
                                        f"Travel by {transport} instead of {trip.transport}",
                                        evaluation, result))
        for stay in stays:
            result = self._try(trip, accommodation=stay)
            if result and result.is_affordable:
                found.append(self._make(ADJUST_ACCOMMODATION,
                                        f"Stay in a {stay} instead of a {trip.accommodation}",
                                        evaluation, result))
        for transport in transports:
            for stay in stays:
                result = self._try(trip, transport=transport, accommodation=stay)
                if result and result.is_affordable:
                    found.append(self._make(ADJUST_BOTH,
                                            f"Travel by {transport} and stay in a {stay}",
                                            evaluation, result))
        return found

    def adjust_category(self, evaluation):
        trip = evaluation.trip
        found = []
        for category in TRAVEL_CATEGORIES:
            if category == trip.travel_category:
                continue
            result = self._try(trip, travel_category=category)
            if result and result.is_affordable:
                found.append(self._make(ADJUST_CATEGORY,
                                        f"Switch from {trip.travel_category} to {category} category",
                                        evaluation, result))
        return found

    # --------------------------------------------------------- 7. compare / rank
    def rank(self, original, alternatives):
        """Score every alternative (0-100) and sort best first.

        score = 100 x ( 0.30 x travellers kept   + 0.25 x days kept
                      + 0.20 x destination match + 0.15 x cheaper than original
                      + 0.10 x remaining budget share )
        Ties are broken by lower total cost, then by description.
        """
        old_trip, old_total = original.trip, original.breakdown.total
        scored = []
        for alt in alternatives:
            trip = alt.trip
            if trip.destination.name == old_trip.destination.name:
                destination_match = 1.0
            elif trip.destination.category == old_trip.destination.category:
                destination_match = 0.6
            else:
                destination_match = 0.2
            cheaper = min(1.0, max(0.0, (old_total - alt.total) / old_total)) if old_total else 0.0
            remaining_share = min(1.0, max(0.0, alt.remaining / trip.budget))
            score = 100 * (WEIGHTS["travellers"] * trip.travellers / old_trip.travellers
                           + WEIGHTS["days"] * trip.days / old_trip.days
                           + WEIGHTS["destination"] * destination_match
                           + WEIGHTS["affordability"] * cheaper
                           + WEIGHTS["remaining"] * remaining_share)
            scored.append(replace(alt, score=round(score, 2)))
        scored.sort(key=lambda a: (-a.score, a.total, a.description))
        return scored

    # ------------------------------------------------------------------ analyse
    def analyse(self, evaluation):
        """Full report for one evaluated trip."""
        if evaluation.is_affordable:
            return OptimizationReport(evaluation, notes=["The plan already fits the budget; "
                                                         "no alternatives are needed."])
        trip = evaluation.trip
        increase = self.budget_increase(evaluation)

        candidates = []
        candidates += self.reduce_travellers(evaluation)
        candidates += self.reduce_duration(evaluation)
        candidates += self.change_destination(evaluation)
        candidates += self.adjust_preferences(evaluation)
        candidates += self.adjust_category(evaluation)

        # Safety net: never recommend something that does not actually fit.
        candidates = [c for c in candidates if c.evaluation.is_affordable]
        ranked = self.rank(evaluation, candidates)

        notes = []
        kinds_found = {c.kind for c in candidates}
        if REDUCE_TRAVELLERS not in kinds_found:
            one = self._try(trip, travellers=1)
            if one:
                notes.append(f"Reducing travellers does not help: even 1 traveller costs "
                             f"{format_pkr(one.breakdown.total)}, more than your budget of "
                             f"{format_pkr(trip.budget)}.")
        if REDUCE_DURATION not in kinds_found:
            shortest = self._try(trip, days=1, nights=0)
            if shortest:
                notes.append(f"Even the shortest trip (1 day, 0 nights) costs "
                             f"{format_pkr(shortest.breakdown.total)}, which is still unaffordable.")
        if CHANGE_DESTINATION not in kinds_found:
            notes.append("No other destination fits your budget with the same travellers, "
                         "duration and preferences.")
        if not ranked:
            notes.append(f"No single change fits the budget. To keep this plan you need at least "
                         f"{format_pkr(increase.minimum_required)} "
                         f"(additional {format_pkr(increase.additional_needed)}).")
        return OptimizationReport(evaluation, increase, ranked, notes)
