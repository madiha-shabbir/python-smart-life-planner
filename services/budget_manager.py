"""MonthlyBudgetManager: keeps several monthly budgets, one of them 'current', and logs activity."""
from collections import deque, namedtuple

from models.budget import Budget, BudgetError
from utils.calculations import format_pkr
from utils.validators import validate_budget_month, validate_budget_type

# One line of the recent-activity history.
Activity = namedtuple("Activity", "action detail")


class MonthlyBudgetManager:
    MAX_ACTIVITY = 10

    def __init__(self):
        self._budgets = {}                               # {(month, budget type): Budget}
        self._current_key = None
        self._activity = deque(maxlen=self.MAX_ACTIVITY)  # newest entries last

    # ------------------------------------------------------------- helpers
    def _log(self, action, detail):
        self._activity.append(Activity(action, detail))

    def recent_activity(self):
        return list(self._activity)

    @property
    def current(self):
        return self._budgets.get(self._current_key)

    def require_current(self):
        budget = self.current
        if budget is None:
            raise BudgetError("No budget selected. Create or select a monthly budget first.")
        return budget

    # ------------------------------------------------------------- budgets
    def create_budget(self, total_amount, month, budget_type):
        budget = Budget(total_amount, month, budget_type)       # validates all three inputs
        if budget.key in self._budgets:
            raise BudgetError(f"A {budget.budget_type} budget for {budget.month} already exists.")
        self._budgets[budget.key] = budget
        self._current_key = budget.key
        self._log("Created budget", f"{budget.budget_type} {budget.month} "
                                    f"({format_pkr(budget.total_amount)})")
        return budget

    def list_budgets(self):
        return [self._budgets[k] for k in sorted(self._budgets)]

    def select_budget(self, month, budget_type):
        key = (validate_budget_month(month), validate_budget_type(budget_type))
        if key not in self._budgets:
            raise BudgetError(f"No {key[1]} budget exists for {key[0]}.")
        self._current_key = key
        self._log("Selected budget", f"{key[1]} {key[0]}")
        return self._budgets[key]

    # ---------------------------------------------------------- categories
    def add_category(self, name, planned=0):
        clean = self.require_current().add_category(name, planned)
        self._log("Added category", clean)
        return clean

    def update_category(self, name, new_name=None, planned=None):
        final = self.require_current().update_category(name, new_name, planned)
        self._log("Updated category", final)
        return final

    def remove_category(self, name):
        removed = self.require_current().remove_category(name)
        self._log("Removed category", removed)
        return removed

    def set_planned(self, name, amount):
        value = self.require_current().set_planned(name, amount)
        self._log("Set planned amount", f"{name}: {format_pkr(value)}")
        return value

    # ------------------------------------------------------------ expenses
    def suggest_expense_id(self):
        return self.require_current().next_expense_id()

    def add_expense(self, expense_id, category, description, amount, expense_date=None):
        expense = self.require_current().add_expense(expense_id, category, description,
                                                     amount, expense_date)
        self._log("Added expense", f"{expense.expense_id}: {expense.category} "
                                   f"{format_pkr(expense.amount)}")
        return expense

    def update_expense(self, expense_id, category=None, description=None, amount=None,
                       expense_date=None):
        expense = self.require_current().update_expense(expense_id, category, description,
                                                        amount, expense_date)
        self._log("Updated expense", expense.expense_id)
        return expense

    def delete_expense(self, expense_id):
        expense = self.require_current().delete_expense(expense_id)
        self._log("Deleted expense", expense.expense_id)
        return expense

    # ------------------------------------------------------------- queries
    def all_expenses(self):
        return self.require_current().expenses()

    def expenses_by_category(self):
        return self.require_current().expenses_by_category()

    def category_summaries(self):
        return self.require_current().category_summaries()

    def summary(self):
        return self.require_current().summary()

    # --------------------------------------------------------- persistence
    def to_list(self):
        """All budgets as plain dictionaries (used by the data manager in a later part)."""
        return [b.to_dict() for b in self.list_budgets()]

    def load_list(self, records):
        """Replace the budgets with saved records. Corrupted records are skipped.

        Returns a list of error messages for the records that were skipped.
        """
        self._budgets, self._current_key, errors = {}, None, []
        if not isinstance(records, list):
            return ["Saved budget data is not a list."]
        for number, record in enumerate(records, start=1):
            try:
                budget = Budget.from_dict(record)
                if budget.key in self._budgets:
                    raise BudgetError("duplicate budget for the same month and type")
                self._budgets[budget.key] = budget
            except (ValueError, TypeError, KeyError) as error:
                errors.append(f"Saved budget #{number} skipped: {error}")
        return errors
