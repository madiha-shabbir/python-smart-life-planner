"""ItineraryGenerator: builds a day-wise itinerary that adapts to the trip's days and nights."""
from dataclasses import dataclass

from utils.calculations import calculate_rooms


@dataclass(frozen=True)
class ItineraryDay:
    day: int
    title: str
    items: tuple

    def to_dict(self):
        return {"day": self.day, "title": self.title, "items": list(self.items)}


class ItineraryGenerator:
    """Uses the destination's `highlights` from destinations.json, so nothing is hardcoded here."""

    def generate(self, trip):
        days, nights = trip.days, trip.nights
        dest, city = trip.destination, trip.departure_city
        sights = getattr(dest, "highlights", None) or [f"the main attractions of {dest.name}"]
        rooms = calculate_rooms(trip.travellers, dest.room_capacity)
        stay = (f"{trip.accommodation} ({rooms} room{'s' if rooms != 1 else ''} "
                f"for {trip.travellers} traveller{'s' if trip.travellers != 1 else ''})")
        position = 0                                  # next sight to use (cycles through the list)

        def pick(count):
            nonlocal position
            chosen = [sights[(position + i) % len(sights)] for i in range(count)]
            position += count
            return chosen

        plan = []
        for day in range(1, days + 1):
            first, last = day == 1, day == days
            single = first and last
            items = []

            if first:
                items.append(f"Depart from {city} by {trip.transport} towards {dest.name} "
                             f"({dest.region}).")
                items.append(f"Travel to {dest.name} and arrive.")
                if nights > 0:
                    items.append(f"Check in: {stay}.")
            elif last and 0 < nights < days:
                items.append(f"Breakfast and check-out from the {trip.accommodation}.")
            else:
                items.append("Breakfast, then start the day's plan.")

            items.append("Sightseeing: " + ", ".join(pick(2 if (single or not (first or last)) else 1)) + ".")
            if single or not (first or last):
                items.append("Local activities and free time (activities are part of the plan's cost).")

            if day <= nights:
                items.append(f"Overnight stay at your {stay}.")
            elif not last:
                items.append("No overnight stay is included in this plan for tonight.")

            if last:
                if nights >= days:
                    items.append(f"Next morning: return journey to {city} by {trip.transport}.")
                else:
                    items.append(f"Return journey: depart for {city} by {trip.transport} "
                                 f"and arrive back home.")

            if single:
                title = "Trip day"
            elif first:
                title = "Departure and arrival"
            elif last:
                title = "Final day and return journey"
            else:
                title = "Sightseeing and activities"
            plan.append(ItineraryDay(day, title, tuple(items)))
        return plan
