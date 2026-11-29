"""TripCostCalculator: turns a Trip into a CostBreakdown."""
from models.trip import CostBreakdown
from utils.calculations import (ACCOMMODATION_FACTORS, EMERGENCY_PERCENT, TRANSPORT_FACTORS,
                                accommodation_cost, activities_cost,
                                calculate_rooms, cost_per_person, emergency_allowance,
                                food_cost, round_money, transportation_cost)


class TripCalculationError(ValueError):
    """Raised when a trip cannot be calculated (for example, missing cost data)."""


class TripCostCalculator:
    def __init__(self, emergency_percent=EMERGENCY_PERCENT):
        if (isinstance(emergency_percent, bool)
                or not isinstance(emergency_percent, (int, float))
                or not 0 <= emergency_percent <= 100):
            raise ValueError("Emergency percentage must be between 0 and 100.")
        self._emergency_percent = emergency_percent

    @property
    def emergency_percent(self):
        return self._emergency_percent

    def calculate(self, trip):
        dest = trip.destination
        category = trip.travel_category
        travellers = trip.travellers

        try:
            rooms = calculate_rooms(travellers, dest.room_capacity)
            transport_rate = dest.cost("transport_per_person", category) * TRANSPORT_FACTORS[trip.transport]
            room_rate = dest.cost("room_cost_per_night", category) * ACCOMMODATION_FACTORS[trip.accommodation]
            transportation = transportation_cost(transport_rate, travellers)
            accommodation = accommodation_cost(room_rate, rooms, trip.nights)
            food = food_cost(dest.cost("food_per_person_day", category), travellers, trip.days)
            activities = activities_cost(dest.cost("activities_per_person", category), travellers)
            miscellaneous = round_money(dest.misc_per_trip)
        except (KeyError, TypeError, ValueError) as error:
            raise TripCalculationError(
                f"Cost information for {dest.name} is missing or invalid: {error}") from None

        subtotal = round_money(transportation + accommodation + food + activities + miscellaneous)
        allowance = emergency_allowance(subtotal, self._emergency_percent)
        total = round_money(subtotal + allowance)

        return CostBreakdown(
            transportation=transportation, rooms=rooms, accommodation=accommodation,
            food=food, activities=activities, miscellaneous=miscellaneous,
            subtotal=subtotal, emergency_percent=self._emergency_percent,
            emergency_allowance=allowance, total=total,
            cost_per_person=cost_per_person(total, travellers))
