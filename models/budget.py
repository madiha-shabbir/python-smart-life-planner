"""Budget model: one monthly budget with categories, planned amounts and actual expenses.

Definitions used everywhere (also in later reports):
    total planned     = sum of planned amounts of all categories
    total actual      = sum of all recorded expenses
    remaining balance = monthly amount - total actual     (negative when overspent)
    savings           = remaining balance, never below 0
    savings %         = savings / monthly amount x 100
    unallocated       = monthly amount - total planned    (never below 0)
A category is overspent when its actual spending is greater than its planned amount.
"""
from collections import Counter, defaultdict, namedtuple
from dataclasses import dataclass, field
from datetime import date

from models.expense import Expense
from utils.calculations import round_money
from utils.validators import (validate_amount, validate_budget_month, validate_budget_type,
                              validate_category_name, validate_date, validate_expense_id,
                              validate_monthly_budget)

HOME_KITCHEN_CATEGORIES = (
    "Grocery", "Electricity", "Gas", "Water", "Internet", "Rent", "Kitchen supplies",
    "Medical expenses", "Transportation", "Emergency savings", "Other")

PERSONAL_FINANCE_CATEGORIES = (
    "Cosmetics and personal care", "Fitness and gym", "Health and medical", "Shopping",
    "Clothing", "Food and restaurants", "Transportation", "Education", "Entertainment",
    "Investments and savings", "Other")

DEFAULT_CATEGORIES = {"Home & Kitchen": HOME_KITCHEN_CATEGORIES,
                      "Personal Finance": PERSONAL_FINANCE_CATEGORIES}

# One row of the category table. difference = planned - actual (negative when overspent).
CategorySummary = namedtuple("CategorySummary", "name planned actual difference overspent")


class BudgetError(ValueError):
    """Raised for budget rule problems (duplicates, missing items, ...)."""


@dataclass(frozen=True)
class BudgetSummary:
    total_available: float
    total_planned: float
    total_actual: float
    remaining_balance: float
    savings: float
    savings_percentage: float
    unallocated: float
    planned_excess: float          # how far planned amounts exceed the monthly amount (0 if they do not)
    overall_overspent: bool
    overspent_amount: float        # actual - monthly amount (0 if not overspent)
    overspent_categories: tuple = field(default_factory=tuple)   # tuple of CategorySummary
    expense_count: int = 0

    @property
    def planned_exceeds_budget(self):
        return self.planned_excess > 0


def _key(text):
    """Case-insensitive lookup key for category names and expense IDs."""
    return str(text).strip().lower()


class Budget:
    def __init__(self, total_amount, month, budget_type):
        self._total = round_money(validate_monthly_budget(total_amount))
        self._month = validate_budget_month(month)
        self._type = validate_budget_type(budget_type)
        self._planned = {}       # {category name: planned amount}   (keeps insertion order)
        self._expenses = {}      # {expense id lower-case: Expense}
        for name in DEFAULT_CATEGORIES[self._type]:
            self._planned[name] = 0.0

    # ------------------------------------------------------------ properties
    @property
    def total_amount(self): return self._total
    @property
    def month(self): return self._month
    @property
    def budget_type(self): return self._type
    @property
    def key(self): return (self._month, self._type)

    def update_total(self, amount):
        self._total = round_money(validate_monthly_budget(amount))

    # ------------------------------------------------------------ categories
    def category_names(self):
        return list(self._planned)

    def _find_category(self, name):
        wanted = _key(name)
        for existing in self._planned:
            if _key(existing) == wanted:
                return existing
        return None

    def _require_category(self, name):
        clean = validate_category_name(name)
        existing = self._find_category(clean)
        if existing is None:
            raise BudgetError(f"Category '{clean}' does not exist.")
        return existing

    def planned_amount(self, name):
        return self._planned[self._require_category(name)]

    def add_category(self, name, planned=0):
        clean = validate_category_name(name)
        if self._find_category(clean) is not None:
            raise BudgetError(f"Category '{clean}' already exists.")
        amount = round_money(validate_amount(planned, "Planned amount"))
        self._planned[clean] = amount
        return clean

    def set_planned(self, name, amount):
        existing = self._require_category(name)
        self._planned[existing] = round_money(validate_amount(amount, "Planned amount"))
        return self._planned[existing]

    def update_category(self, name, new_name=None, planned=None):
        """Rename a category and/or change its planned amount. Everything is checked first."""
        existing = self._require_category(name)
        final_name = existing
        if new_name is not None:
            final_name = validate_category_name(new_name)
            clash = self._find_category(final_name)
            if clash is not None and clash != existing:
                raise BudgetError(f"Category '{final_name}' already exists.")
        final_planned = (round_money(validate_amount(planned, "Planned amount"))
                         if planned is not None else self._planned[existing])

        if final_name != existing:
            # rebuild the dict so the category keeps its position, and move its expenses
            self._planned = {(final_name if n == existing else n): (final_planned if n == existing else a)
                             for n, a in self._planned.items()}
            for expense in self._expenses.values():
                if expense.category == existing:
                    expense.update(category=final_name)
        else:
            self._planned[existing] = final_planned
        return final_name

    def remove_category(self, name):
        existing = self._require_category(name)
        used = sum(1 for e in self._expenses.values() if e.category == existing)
        if used:
            raise BudgetError(f"Category '{existing}' has {used} expense(s). "
                              f"Delete or move them before removing the category.")
        del self._planned[existing]
        return existing

    # -------------------------------------------------------------- expenses
    def expenses(self):
        return list(self._expenses.values())

    def has_expense(self, expense_id):
        return _key(expense_id) in self._expenses

    def get_expense(self, expense_id):
        key = _key(validate_expense_id(expense_id))
        if key not in self._expenses:
            raise BudgetError(f"Expense '{str(expense_id).strip()}' does not exist.")
        return self._expenses[key]

    def next_expense_id(self):
        number = len(self._expenses) + 1
        while f"E{number:03d}".lower() in self._expenses:
            number += 1
        return f"E{number:03d}"

    def _default_date(self):
        today = date.today().isoformat()
        return today if today.startswith(self._month) else f"{self._month}-01"

    def _check_date_in_month(self, expense_date):
        if not expense_date.startswith(self._month + "-"):
            raise BudgetError(f"Expense date {expense_date} is outside the budget month {self._month}.")

    def add_expense(self, expense_id, category, description, amount, expense_date=None):
        category = self._require_category(category)
        clean_id = validate_expense_id(expense_id)
        if _key(clean_id) in self._expenses:
            raise BudgetError(f"Expense ID '{clean_id}' already exists.")
        expense_date = validate_date(expense_date) if expense_date else self._default_date()
        self._check_date_in_month(expense_date)
        expense = Expense(clean_id, category, description, amount, expense_date)
        self._expenses[_key(clean_id)] = expense
        return expense

    def update_expense(self, expense_id, category=None, description=None, amount=None,
                       expense_date=None):
        expense = self.get_expense(expense_id)
        if category is not None:
            category = self._require_category(category)
        if expense_date is not None:
            expense_date = validate_date(expense_date)
            self._check_date_in_month(expense_date)
        expense.update(category=category, description=description, amount=amount,
                       expense_date=expense_date)
        return expense

    def delete_expense(self, expense_id):
        expense = self.get_expense(expense_id)
        del self._expenses[_key(expense.expense_id)]
        return expense

    # ----------------------------------------------------------- calculations
    def expenses_by_category(self):
        """{category: [Expense, ...]} for every category (empty list when no expenses)."""
        grouped = defaultdict(list)
        for expense in self._expenses.values():
            grouped[expense.category].append(expense)
        return {name: grouped.get(name, []) for name in self._planned}

    def actual_by_category(self):
        """Counter of actual spending per category."""
        totals = Counter()
        for expense in self._expenses.values():
            totals[expense.category] += expense.amount
        return totals

    def category_summaries(self):
        totals = self.actual_by_category()
        rows = []
        for name, planned in self._planned.items():
            actual = round_money(totals.get(name, 0))
            rows.append(CategorySummary(name, planned, actual,
                                        round_money(planned - actual), actual > planned))
        return rows

    def total_planned(self):
        return round_money(sum(self._planned.values()))

    def total_actual(self):
        return round_money(sum(e.amount for e in self._expenses.values()))

    def summary(self):
        planned, actual, total = self.total_planned(), self.total_actual(), self._total
        remaining = round_money(total - actual)
        savings = max(0.0, remaining)
        return BudgetSummary(
            total_available=total,
            total_planned=planned,
            total_actual=actual,
            remaining_balance=remaining,
            savings=savings,
            savings_percentage=round(savings / total * 100, 2),
            unallocated=max(0.0, round_money(total - planned)),
            planned_excess=max(0.0, round_money(planned - total)),
            overall_overspent=actual > total,
            overspent_amount=max(0.0, round_money(actual - total)),
            overspent_categories=tuple(r for r in self.category_summaries() if r.overspent),
            expense_count=len(self._expenses))

    # ----------------------------------------------------------- persistence
    def to_dict(self):
        return {"total_amount": self._total, "month": self._month, "budget_type": self._type,
                "categories": [{"name": n, "planned": a} for n, a in self._planned.items()],
                "expenses": [e.to_dict() for e in self._expenses.values()]}

    @classmethod
    def from_dict(cls, data):
        """Rebuild a budget from saved data. Raises ValueError (or a subclass) if it is corrupted."""
        if not isinstance(data, dict):
            raise BudgetError("Saved budget is not valid.")
        budget = cls(data.get("total_amount"), data.get("month"), data.get("budget_type"))
        categories, expenses = data.get("categories"), data.get("expenses", [])
        if not isinstance(categories, list) or not isinstance(expenses, list):
            raise BudgetError("Saved budget has invalid categories or expenses.")
        budget._planned.clear()
        for item in categories:
            if not isinstance(item, dict):
                raise BudgetError("Saved category is not valid.")
            budget.add_category(item.get("name"), item.get("planned", 0))
        for item in expenses:
            if not isinstance(item, dict):
                raise BudgetError("Saved expense is not valid.")
            budget.add_expense(item.get("expense_id"), item.get("category"),
                               item.get("description", ""), item.get("amount"), item.get("date"))
        return budget

    def __repr__(self):
        return f"Budget({self._month!r}, {self._type!r}, total={self._total})"
