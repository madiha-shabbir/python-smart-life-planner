"""Destination model with validated cost data."""
from utils.validators import TRAVEL_CATEGORIES

_COST_FIELDS = ("transport_per_person", "room_cost_per_night",
                "food_per_person_day", "activities_per_person")


class DestinationDataError(ValueError):
    """Raised when a destination record is missing or has invalid cost data."""


class Destination:
    def __init__(self, name, region, category, room_capacity, costs,
                 misc_per_trip, transport_types, accommodation_types):
        self._name = name
        self._region = region
        self._category = category
        self._room_capacity = room_capacity
        self._costs = costs                      # dict: field -> {category: amount}
        self._misc_per_trip = misc_per_trip
        self._transport_types = list(transport_types)
        self._accommodation_types = list(accommodation_types)

    # ----- read-only properties (encapsulation) -----
    @property
    def name(self): return self._name
    @property
    def region(self): return self._region
    @property
    def category(self): return self._category
    @property
    def room_capacity(self): return self._room_capacity
    @property
    def misc_per_trip(self): return self._misc_per_trip
    @property
    def transport_types(self): return list(self._transport_types)
    @property
    def accommodation_types(self): return list(self._accommodation_types)

    def cost(self, field, travel_category):
        return self._costs[field][travel_category]

    def supports(self, transport=None, accommodation=None):
        ok_t = transport is None or transport in self._transport_types
        ok_a = accommodation is None or accommodation in self._accommodation_types
        return ok_t and ok_a

    # ----- construction / serialisation -----
    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            raise DestinationDataError("Destination record is not valid.")
        name = str(data.get("name", "")).strip()
        if not name:
            raise DestinationDataError("Destination has no name.")

        for key in ("region", "category"):
            if not str(data.get(key, "")).strip():
                raise DestinationDataError(f"{name}: missing '{key}'.")

        capacity = data.get("room_capacity")
        if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity <= 0:
            raise DestinationDataError(f"{name}: invalid room capacity.")

        misc = data.get("misc_per_trip")
        if isinstance(misc, bool) or not isinstance(misc, (int, float)) or misc < 0:
            raise DestinationDataError(f"{name}: invalid miscellaneous cost.")

        costs = {}
        for field in _COST_FIELDS:
            table = data.get(field)
            if not isinstance(table, dict):
                raise DestinationDataError(f"{name}: missing cost data '{field}'.")
            for cat in TRAVEL_CATEGORIES:
                value = table.get(cat)
                if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
                    raise DestinationDataError(f"{name}: invalid '{field}' for {cat}.")
            costs[field] = {cat: table[cat] for cat in TRAVEL_CATEGORIES}

        transport = data.get("transport_types") or []
        accommodation = data.get("accommodation_types") or []
        if not transport or not accommodation:
            raise DestinationDataError(f"{name}: transport or accommodation types missing.")

        return cls(name, str(data["region"]).strip(), str(data["category"]).strip(),
                   capacity, costs, misc, transport, accommodation)

    def to_dict(self):
        data = {"name": self._name, "region": self._region, "category": self._category,
                "room_capacity": self._room_capacity, "misc_per_trip": self._misc_per_trip,
                "transport_types": self.transport_types,
                "accommodation_types": self.accommodation_types}
        data.update({field: dict(self._costs[field]) for field in _COST_FIELDS})
        return data

    def __repr__(self):
        return f"Destination({self._name!r}, {self._category!r})"


def load_destinations(raw_data):
    """Build a {lowercase name: Destination} dict. Invalid records are skipped and reported.

    Returns (destinations, errors).
    """
    destinations, errors = {}, []
    for record in raw_data.get("destinations", []):
        try:
            dest = Destination.from_dict(record)
            destinations[dest.name.lower()] = dest
        except DestinationDataError as error:
            errors.append(str(error))
    return destinations, errors
