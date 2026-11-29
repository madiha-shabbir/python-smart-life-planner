from services.feasibility_checker import TripFeasibilityChecker

def test_within_budget():
    r=TripFeasibilityChecker().check(90000,100000); assert r.status=='Within Budget' and r.remaining==10000 and r.shortage==0

def test_exact_budget():
    r=TripFeasibilityChecker().check(100000,100000); assert r.status=='Exactly Within Budget' and r.remaining==0 and r.shortage==0

def test_over_budget():
    r=TripFeasibilityChecker().check(125000,100000); assert r.status=='Over Budget' and r.remaining==0 and r.shortage==25000
