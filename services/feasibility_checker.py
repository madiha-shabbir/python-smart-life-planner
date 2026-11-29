"""TripFeasibilityChecker: compares total cost with the available budget."""
from dataclasses import dataclass

from utils.calculations import round_money

WITHIN_BUDGET = "Within Budget"
EXACTLY_WITHIN_BUDGET = "Exactly Within Budget"
OVER_BUDGET = "Over Budget"


@dataclass(frozen=True)
class FeasibilityResult:
    status: str
    budget: float
    total_cost: float
    remaining: float   # money left over (0 if exact or over budget)
    shortage: float    # money missing (0 if within or exact)

    @property
    def is_affordable(self):
        return self.status != OVER_BUDGET


class TripFeasibilityChecker:
    def check(self, total_cost, budget):
        if budget <= 0:
            raise ValueError("Budget must be greater than zero.")
        if total_cost < 0:
            raise ValueError("Total cost cannot be negative.")

        budget = round_money(budget)
        total_cost = round_money(total_cost)
        difference = round_money(budget - total_cost)

        if difference > 0:
            status, remaining, shortage = WITHIN_BUDGET, difference, 0.0
        elif difference == 0:
            status, remaining, shortage = EXACTLY_WITHIN_BUDGET, 0.0, 0.0
        else:
            status, remaining, shortage = OVER_BUDGET, 0.0, abs(difference)

        return FeasibilityResult(status, budget, total_cost, remaining, shortage)

    def check_trip(self, trip, breakdown):
        return self.check(breakdown.total, trip.budget)
