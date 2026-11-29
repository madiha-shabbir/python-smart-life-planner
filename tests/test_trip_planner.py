from pathlib import Path
import pytest
from models.trip import Trip
from services.trip_planner import TripPlanner, TripPlanSession
from utils.data_manager import DataManager
from utils.validators import ValidationError

@pytest.fixture
def planner(): return TripPlanner.from_data_manager(DataManager(Path('.')))

def test_destination_list_and_lookup(planner):
    assert len(planner.destination_names()) == 9
    assert planner.find_destination('Murree').name == 'Murree'
    assert planner.get_destination('Hunza').region

def test_create_and_evaluate_trip(planner):
    trip=planner.create_trip(100000,2,'Murree','Islamabad',3,2,'Standard','Bus','Hotel','Mountains')
    evaluation=planner.evaluate(trip)
    assert isinstance(trip,Trip)
    assert evaluation.breakdown.total > 0
    assert evaluation.feasibility.status in {'Within Budget','Exactly Within Budget','Over Budget'}

def test_zero_night_trip_has_no_accommodation_cost(planner):
    trip=planner.create_trip(100000,2,'Lahore','Islamabad',1,0,'Budget','Bus','Hotel','Historical Places')
    result=planner.evaluate(trip)
    assert result.breakdown.accommodation == 0

def test_invalid_destination_and_nights_are_rejected(planner):
    with pytest.raises(ValidationError):
        planner.create_trip(100000,2,'Unknown','Islamabad',3,2,'Standard','Bus','Hotel','Any')
    with pytest.raises(ValidationError):
        planner.create_trip(100000,2,'Murree','Islamabad',2,3,'Standard','Bus','Hotel','Mountains')

def test_plan_session_cancel_preserves_confirmed_plan(planner):
    trip=planner.create_trip(50000,2,'Murree','Islamabad',3,2,'Budget','Bus','Guest House','Mountains')
    confirmed=planner.evaluate(trip)
    session=TripPlanSession(planner,confirmed=confirmed)
    session.propose_changes(budget=100000)
    assert session.has_pending
    session.cancel()
    assert not session.has_pending
    assert session.confirmed.feasibility.budget == 50000


def test_confirmed_trip_changes_are_recalculated_and_committed(planner):
    original = planner.create_trip(100000, 2, 'Murree', 'Islamabad', 3, 2,
                                   'Standard', 'Bus', 'Hotel', 'Mountains')
    session = TripPlanSession(planner, confirmed=planner.evaluate(original))
    pending = session.propose_changes(travellers=3, days=4, nights=3, budget=150000)
    assert pending.trip.travellers == 3
    assert pending.trip.days == 4 and pending.trip.nights == 3
    assert pending.trip.budget == 150000
    assert session.confirm().trip.travellers == 3
    assert session.pending is None


def test_unconfirmed_changes_do_not_replace_confirmed_plan(planner):
    original = planner.create_trip(100000, 2, 'Murree', 'Islamabad', 3, 2,
                                   'Standard', 'Bus', 'Hotel', 'Mountains')
    session = TripPlanSession(planner, confirmed=planner.evaluate(original))
    session.propose_changes(destination='Hunza', travellers=4)
    assert session.confirmed.trip.destination.name == 'Murree'
    assert session.working.trip.destination.name == 'Hunza'
    # Leaving the pending plan unconfirmed leaves the confirmed snapshot unchanged.
    assert session.confirmed.trip.travellers == 2
