from pathlib import Path
from services.trip_calculator import TripCostCalculator
from services.trip_planner import TripPlanner
from utils.data_manager import DataManager
from utils.calculations import calculate_rooms, accommodation_cost

def test_room_calculation_uses_ceiling():
    assert calculate_rooms(1,2)==1 and calculate_rooms(3,2)==2 and calculate_rooms(4,2)==2

def test_zero_nights_and_normal_costs():
    planner=TripPlanner.from_data_manager(DataManager(Path('.')))
    trip=planner.create_trip(100000,3,'Murree','Islamabad',3,0,'Standard','Bus','Hotel','Mountains')
    result=TripCostCalculator().calculate(trip)
    assert result.transportation>0 and result.food>0 and result.accommodation==0 and result.total>=result.subtotal

def test_accommodation_formula(): assert accommodation_cost(1000,2,3)==6000
