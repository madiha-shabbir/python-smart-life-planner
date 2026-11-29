"""Trip model (the user's inputs) and CostBreakdown (the calculated result)."""
from dataclasses import asdict, dataclass

from models.destination import Destination
from utils.validators import (ValidationError, validate_accommodation_preference,
                              validate_budget, validate_days, validate_departure_city,
                              validate_destination_type, validate_nights,
                              validate_transport_preference, validate_travel_category,
                              validate_travellers)


class Trip:
    """Holds one validated set of trip inputs. Invalid values raise ValidationError."""

    def __init__(self, budget, travellers, destination, departure_city, days, nights,
                 travel_category, transport, accommodation, destination_type="Any"):
        self._budget = validate_budget(budget)
        self._travellers = validate_travellers(travellers)
        self._days = validate_days(days)
        self._nights = validate_nights(nights, self._days)
        self._travel_category = validate_travel_category(travel_category)
        self._destination_type = validate_destination_type(destination_type)
        self._departure_city = validate_departure_city(departure_city)
        self._transport = validate_transport_preference(transport)
        self._accommodation = validate_accommodation_preference(accommodation)

        if not isinstance(destination, Destination):
            raise ValidationError("A valid destination is required.")
        if self._destination_type != "Any" and destination.category != self._destination_type:
            raise ValidationError(
                f"{destination.name} is a {destination.category} destination, "
                f"not {self._destination_type}.")
        if self._transport not in destination.transport_types:
            raise ValidationError(
                f"{destination.name} does not offer '{self._transport}' transport. "
                f"Available: {', '.join(destination.transport_types)}.")
        if self._accommodation not in destination.accommodation_types:
            raise ValidationError(
                f"{destination.name} does not offer '{self._accommodation}' accommodation. "
                f"Available: {', '.join(destination.accommodation_types)}.")
        self._destination = destination

    @property
    def budget(self): return self._budget
    @property
    def travellers(self): return self._travellers
    @property
    def destination(self): return self._destination
    @property
    def departure_city(self): return self._departure_city
    @property
    def days(self): return self._days
    @property
    def nights(self): return self._nights
    @property
    def travel_category(self): return self._travel_category
    @property
    def transport(self): return self._transport
    @property
    def accommodation(self): return self._accommodation
    @property
    def destination_type(self): return self._destination_type

    def to_dict(self):
        return {"budget": self._budget, "travellers": self._travellers,
                "destination": self._destination.name,
                "departure_city": self._departure_city,
                "days": self._days, "nights": self._nights,
                "travel_category": self._travel_category,
                "transport": self._transport, "accommodation": self._accommodation,
                "destination_type": self._destination_type}

    def __repr__(self):
        return (f"Trip({self._destination.name!r}, travellers={self._travellers}, "
                f"days={self._days}, nights={self._nights}, {self._travel_category!r})")


@dataclass(frozen=True)
class CostBreakdown:
    """All calculated costs for one trip."""
    transportation: float
    rooms: int
    accommodation: float
    food: float
    activities: float
    miscellaneous: float
    subtotal: float
    emergency_percent: float
    emergency_allowance: float
    total: float
    cost_per_person: float

    def line_items(self):
        """(label, amount) pairs in display order, excluding the total."""
        return [
            ("Transportation", self.transportation),
            ("Accommodation", self.accommodation),
            ("Food", self.food),
            ("Activities", self.activities),
            ("Miscellaneous", self.miscellaneous),
            (f"Emergency allowance ({self.emergency_percent:g}%)", self.emergency_allowance),
        ]

    def to_dict(self):
        return asdict(self)
