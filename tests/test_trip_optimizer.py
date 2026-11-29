from pathlib import Path
from services.trip_optimizer import TripOptimizer
from services.trip_planner import TripPlanner
from utils.data_manager import DataManager

def test_optimizer_finds_verified_alternatives_for_over_budget_plan():
    p=TripPlanner.from_data_manager(DataManager(Path('.')))
    t=p.create_trip(100000,3,'Skardu','Islamabad',3,2,'Standard','Bus','Hotel','Mountains')
    e=p.evaluate(t); assert e.feasibility.status=='Over Budget'
    report=TripOptimizer(p).analyse(e)
    assert report.budget_increase.verified
    assert all(a.evaluation.is_affordable for a in report.alternatives)
    assert all(a.total <= t.budget for a in report.alternatives)

def test_optimizer_for_affordable_plan_needs_no_alternatives():
    p=TripPlanner.from_data_manager(DataManager(Path('.')))
    t=p.create_trip(200000,2,'Murree','Islamabad',3,2,'Standard','Bus','Hotel','Mountains')
    e=p.evaluate(t); report=TripOptimizer(p).analyse(e)
    assert e.is_affordable and report.alternatives==[]
