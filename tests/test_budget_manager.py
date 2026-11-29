import pytest
from models.budget import Budget, BudgetError
from services.budget_manager import MonthlyBudgetManager

def test_budget_categories_and_expenses():
    m=MonthlyBudgetManager(); b=m.create_budget(100000,'2026-11','Home & Kitchen')
    m.add_category('Test Food',20000); m.add_expense('E001','Test Food','Groceries',5000,'2026-11-10')
    s=m.summary(); assert b.total_amount==100000 and s.total_planned==20000 and s.total_actual==5000 and s.remaining_balance==95000 and s.savings==95000

def test_planned_and_actual_overspending():
    b=Budget(10000,'2026-11','Personal Finance'); b.add_category('Test',3000); b.add_expense('E001','Test','Shopping',4000,'2026-11-05')
    row=next(r for r in b.category_summaries() if r.name=='Test'); assert row.overspent and row.difference==-1000

def test_duplicate_expense_and_wrong_month_are_rejected():
    b=Budget(10000,'2026-11','Home & Kitchen'); b.add_category('Test'); b.add_expense('E001','Test','Item',100,'2026-11-01')
    with pytest.raises(BudgetError): b.add_expense('E001','Test','Duplicate',50,'2026-11-02')
    with pytest.raises(BudgetError): b.add_expense('E002','Test','Wrong month',50,'2026-12-01')

def test_budget_round_trip():
    b=Budget(50000,'2026-11','Home & Kitchen'); b.add_category('Custom',4000); b.add_expense('E001','Custom','Supplies',1000,'2026-11-12')
    r=Budget.from_dict(b.to_dict()); assert r.total_amount==b.total_amount and r.month==b.month and r.budget_type==b.budget_type and r.total_actual()==1000


def test_category_duplicate_update_delete_and_custom_category():
    b = Budget(50000, '2026-11', 'Home & Kitchen')
    b.add_category('Custom', 10000)
    with pytest.raises(BudgetError):
        b.add_category('custom', 2000)
    b.add_expense('X1', 'Custom', 'Supplies', 2500, '2026-11-10')
    b.update_expense('X1', amount=3000, description='Updated supplies')
    assert b.get_expense('X1').amount == 3000
    assert b.get_expense('X1').description == 'Updated supplies'
    b.delete_expense('X1')
    assert b.total_actual() == 0
    b.update_category('Custom', new_name='Office', planned=12000)
    assert b.planned_amount('Office') == 12000


def test_empty_expenses_savings_and_percentage():
    b = Budget(20000, '2026-11', 'Personal Finance')
    summary = b.summary()
    assert summary.total_actual == 0
    assert summary.savings == 20000
    assert summary.savings_percentage == 100
    assert summary.overspent_categories == ()


def test_invalid_budget_and_nonexistent_expense_are_rejected():
    with pytest.raises(ValueError):
        Budget(0, '2026-11', 'Home & Kitchen')
    b = Budget(20000, '2026-11', 'Home & Kitchen')
    with pytest.raises(BudgetError):
        b.update_expense('MISSING', amount=100)
    with pytest.raises(BudgetError):
        b.delete_expense('MISSING')
