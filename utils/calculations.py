"""Pure calculation helpers for the Trip Planner. No input/output happens here."""
import math

# Emergency allowance is this percentage of the subtotal (assumption, see README).
EMERGENCY_PERCENT = 10

# Multipliers used by the TripCostCalculator for preference-based estimates.
TRANSPORT_FACTORS = {"Bus": 1.0, "Car": 1.3, "Flight": 2.0}
ACCOMMODATION_FACTORS = {"Guest House": 0.7, "Hotel": 1.0, "Resort": 1.8}


def round_money(amount):
    """Round to 2 decimals so comparisons such as 'exactly within budget' are reliable."""
    return round(float(amount), 2)


def calculate_rooms(travellers, room_capacity):
    """Required rooms = ceiling(travellers / room capacity)."""
    if travellers <= 0:
        raise ValueError("Travellers must be at least 1.")
    if room_capacity <= 0:
        raise ValueError("Room capacity must be at least 1.")
    return math.ceil(travellers / room_capacity)


def transportation_cost(cost_per_person, travellers):
    return round_money(cost_per_person * travellers)


def accommodation_cost(room_cost_per_night, rooms, nights):
    """Zero nights always gives zero accommodation cost."""
    return round_money(room_cost_per_night * rooms * nights)


def food_cost(food_per_person_day, travellers, days):
    return round_money(food_per_person_day * travellers * days)


def activities_cost(activities_per_person, travellers):
    return round_money(activities_per_person * travellers)


def emergency_allowance(subtotal, percent=EMERGENCY_PERCENT):
    return round_money(subtotal * percent / 100)


def cost_per_person(total, travellers):
    if travellers <= 0:
        raise ValueError("Travellers must be at least 1.")
    return round_money(total / travellers)


def format_pkr(amount):
    """Format money like 'PKR 127,600' (decimals only when needed)."""
    amount = round_money(amount)
    if amount == int(amount):
        return f"PKR {int(amount):,}"
    return f"PKR {amount:,.2f}"
