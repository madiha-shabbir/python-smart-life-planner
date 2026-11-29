"""Expense model (used by the Monthly Budget Manager in a later part)."""
from datetime import date

from utils.validators import (validate_amount, validate_category_name,
                              validate_date, validate_expense_id)


class Expense:
    def __init__(self, expense_id, category, description, amount, expense_date=None):
        self._id = validate_expense_id(expense_id)
        self._category = validate_category_name(category)
        self._description = " ".join(str(description).split()) or "No description"
        self._amount = validate_amount(amount, "Expense amount", allow_zero=False)
        self._date = validate_date(expense_date or date.today().isoformat())

    @property
    def expense_id(self): return self._id
    @property
    def category(self): return self._category
    @property
    def description(self): return self._description
    @property
    def amount(self): return self._amount
    @property
    def date(self): return self._date

    def update(self, category=None, description=None, amount=None, expense_date=None):
        """Validates everything first, so a bad value never leaves a half-updated expense."""
        new_category = validate_category_name(category) if category is not None else self._category
        new_amount = (validate_amount(amount, "Expense amount", allow_zero=False)
                      if amount is not None else self._amount)
        new_date = validate_date(expense_date) if expense_date is not None else self._date
        new_description = (" ".join(str(description).split()) or "No description"
                           if description is not None else self._description)
        self._category, self._amount = new_category, new_amount
        self._date, self._description = new_date, new_description

    def to_dict(self):
        return {"expense_id": self._id, "category": self._category,
                "description": self._description, "amount": self._amount, "date": self._date}

    @classmethod
    def from_dict(cls, data):
        return cls(data.get("expense_id"), data.get("category", ""),
                   data.get("description", ""), data.get("amount"), data.get("date"))

    def __repr__(self):
        return f"Expense({self._id!r}, {self._category!r}, {self._amount})"
