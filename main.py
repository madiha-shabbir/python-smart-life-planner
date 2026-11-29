"""Smart Life Planner - main entry point.

Part 1: Pakistan Trip Planner. Other menu items are placeholders for later parts.
"""
import sys

from services.trip_planner import TripPlanner
from utils.calculations import format_pkr
from utils.data_manager import DataError, DataManager
from utils.validators import (ACCOMMODATION_TYPES, DESTINATION_TYPES, TRANSPORT_TYPES,
                              TRAVEL_CATEGORIES, ValidationError,
                              validate_accommodation_preference, validate_budget,
                              validate_days, validate_departure_city,
                              validate_destination_type, validate_menu_choice,
                              validate_nights, validate_transport_preference,
                              validate_travel_category, validate_travellers)

LINE = "=" * 58


class InputCancelled(Exception):
    """Raised when the user types 'cancel' while entering trip details."""


class SmartLifePlanner:
    """Menu controller. All calculations live in the services, not here."""

    def __init__(self):
        self.data_manager = DataManager()
        self.planner = TripPlanner.from_data_manager(self.data_manager)  # may raise DataError
        self.current = None          # latest TripEvaluation
        self.inputs = {}             # latest validated common inputs

    # ---------- input helper ----------
    @staticmethod
    def ask(prompt, validator=None, *args):
        """Keep asking until the value is valid. Typing 'cancel' aborts."""
        while True:
            raw = input(prompt).strip()
            if raw.lower() == "cancel":
                raise InputCancelled
            if validator is None:
                return raw
            try:
                return validator(raw, *args)
            except ValidationError as error:
                print(f"  Error: {error}")

    # ---------- main menu ----------
    def run(self):
        print(f"\n{LINE}\n  SMART LIFE PLANNER\n{LINE}")
        for message in self.planner.load_errors:
            print(f"  Warning: skipped a destination record ({message})")
        while True:
            try:
                self.show_main_menu()
                choice = self.ask("Choose an option (1-5): ", validate_menu_choice, range(1, 6))
                if choice == "5":
                    print("Goodbye!")
                    return
                self.handle_main_choice(choice)
            except InputCancelled:
                continue
            except (EOFError, KeyboardInterrupt):
                print("\nGoodbye!")
                return

    @staticmethod
    def show_main_menu():
        print("\nMAIN MENU")
        print("  1. Pakistan Trip Planner")
        print("  2. Monthly Budget Manager")
        print("  3. View Previous Reports")
        print("  4. Developer Information")
        print("  5. Exit")

    def handle_main_choice(self, choice):
        if choice == "1":
            self.trip_menu()
        elif choice == "2":
            print("Monthly Budget Manager will be added in a later part.")
        elif choice == "3":
            print("Previous reports will be available in a later part.")
        elif choice == "4":
            self.show_developer_info()

    def show_developer_info(self):
        try:
            info = self.data_manager.load_developer_config()
        except DataError as error:
            print(f"Developer information is unavailable: {error}")
            return
        print(f"\nDeveloper : {info['developer_name']}")
        print(f"GitHub    : {info['github_username']}")
        print(f"Email     : {info['email']}")

    # ---------- trip planner submenu ----------
    def trip_menu(self):
        while True:
            print("\nPAKISTAN TRIP PLANNER")
            print("  1. Plan a new trip")
            print("  2. View current plan")
            print("  3. Compare all destinations for current plan")
            print("  4. View destination list")
            print("  5. Back to main menu")
            choice = self.ask("Choose an option (1-5): ", validate_menu_choice, range(1, 6))
            if choice == "5":
                return
            if choice == "1":
                self.plan_new_trip()
            elif choice == "2":
                self.view_current_plan()
            elif choice == "3":
                self.compare_current_plan()
            elif choice == "4":
                self.show_destinations()

    def plan_new_trip(self):
        print("\n(Type 'cancel' at any prompt to stop.)")
        try:
            inputs = self.collect_common_inputs()
            trip = self.choose_trip(inputs)
        except InputCancelled:
            print("Planning cancelled. Your previous plan (if any) is unchanged.")
            return
        if trip is None:
            return
        self.inputs = inputs
        self.current = self.planner.evaluate(trip)
        self.show_evaluation(self.current)

    def collect_common_inputs(self):
        budget = self.ask("Available budget in PKR: ", validate_budget)
        travellers = self.ask("Number of travellers: ", validate_travellers)
        city = self.ask("Departure city: ", validate_departure_city)
        days = self.ask("Number of days: ", validate_days)
        nights = self.ask(f"Number of nights (0 to {days}): ", validate_nights, days)
        category = self.ask(f"Travel category ({'/'.join(TRAVEL_CATEGORIES)}): ",
                            validate_travel_category)
        transport = self.ask(f"Transportation preference ({'/'.join(TRANSPORT_TYPES)}): ",
                             validate_transport_preference)
        stay = self.ask(f"Accommodation preference ({'/'.join(ACCOMMODATION_TYPES)}): ",
                        validate_accommodation_preference)
        return {"budget": budget, "travellers": travellers, "departure_city": city,
                "days": days, "nights": nights, "travel_category": category,
                "transport": transport, "accommodation": stay}

    def choose_trip(self, inputs):
        """Ask for a destination name or type and return a Trip (or None)."""
        prompt = f"Destination name, or type ({' / '.join(DESTINATION_TYPES)}): "
        while True:
            text = self.ask(prompt)
            destination = self.planner.find_destination(text)
            if destination is not None:
                try:
                    return self.planner.create_trip(destination_name=destination.name, **inputs)
                except ValidationError as error:
                    print(f"  Error: {error}")
                    continue
            try:
                dest_type = validate_destination_type(text)
            except ValidationError:
                print(f"  Error: '{text}' is not a known destination or type. "
                      f"Destinations: {', '.join(self.planner.destination_names())}.")
                continue
            return self.pick_from_comparison(dest_type, inputs)

    def pick_from_comparison(self, dest_type, inputs):
        evaluations, skipped = self.planner.compare_destinations(dest_type, **inputs)
        for name, reason in skipped.items():
            print(f"  Skipped {name}: {reason}")
        if not evaluations:
            print("No destination of this type matches your preferences.")
            return None

        print(f"\nDestinations for type '{dest_type}' (cheapest first):")
        self.print_comparison(evaluations)
        affordable = [e for e in evaluations if e.is_affordable]
        if not affordable:
            cheapest = evaluations[0]
            print(f"\nNo destination fits your budget. Cheapest is "
                  f"{cheapest.trip.destination.name}, short by "
                  f"{format_pkr(cheapest.feasibility.shortage)}.")

        by_name = {e.trip.destination.name.lower(): e for e in evaluations}
        while True:
            text = self.ask("Enter a destination from the list (Enter = cheapest): ")
            if text == "":
                return evaluations[0].trip
            chosen = by_name.get(" ".join(text.split()).lower())
            if chosen is not None:
                return chosen.trip
            print("  Error: please type one of the destinations shown above.")

    # ---------- display ----------
    @staticmethod
    def print_comparison(evaluations):
        print(f"{'Destination':<12}{'Category':<19}{'Total cost':>15}  Status")
        for e in evaluations:
            dest = e.trip.destination
            print(f"{dest.name:<12}{dest.category:<19}"
                  f"{format_pkr(e.breakdown.total):>15}  {e.feasibility.status}")

    def show_evaluation(self, evaluation):
        trip, cost, result = evaluation.trip, evaluation.breakdown, evaluation.feasibility
        dest = trip.destination
        print(f"\n{LINE}\n  PAKISTAN TRIP PLAN\n{LINE}")
        print(f"Destination : {dest.name} ({dest.region}, {dest.category})")
        print(f"From        : {trip.departure_city}")
        print(f"Travellers  : {trip.travellers}")
        print(f"Duration    : {trip.days} day(s), {trip.nights} night(s)")
        print(f"Category    : {trip.travel_category}")
        print(f"Transport   : {trip.transport}    Stay: {trip.accommodation}")
        if trip.nights > 0:
            print(f"Rooms       : {cost.rooms} (capacity {dest.room_capacity} per room)")
        else:
            print("Rooms       : none needed (zero-night trip)")
        print("-" * 58)
        for label, amount in cost.line_items():
            print(f"{label:<34}{format_pkr(amount):>24}")
        print("-" * 58)
        print(f"{'TOTAL ESTIMATED COST':<34}{format_pkr(cost.total):>24}")
        print(f"{'Cost per person':<34}{format_pkr(cost.cost_per_person):>24}")
        print(f"{'Available budget':<34}{format_pkr(result.budget):>24}")
        if result.shortage > 0:
            print(f"{'Shortage':<34}{format_pkr(result.shortage):>24}")
        else:
            print(f"{'Remaining budget':<34}{format_pkr(result.remaining):>24}")
        print(f"Status      : {result.status}")
        if cost.subtotal <= trip.budget < cost.total:
            print("Note        : Your budget covers the base costs but not the emergency allowance.")
        print(f"\n{self.planner.disclaimer}")

    def view_current_plan(self):
        if self.current is None:
            print("No trip has been planned yet. Choose 'Plan a new trip' first.")
            return
        self.show_evaluation(self.current)

    def compare_current_plan(self):
        if self.current is None:
            print("No trip has been planned yet. Choose 'Plan a new trip' first.")
            return
        evaluations, skipped = self.planner.compare_destinations("Any", **self.inputs)
        for name, reason in skipped.items():
            print(f"  Skipped {name}: {reason}")
        if not evaluations:
            print("No destination matches your current preferences.")
            return
        print("\nAll destinations with your current inputs (cheapest first):")
        self.print_comparison(evaluations)
        if not any(e.is_affordable for e in evaluations):
            print("\nNo destination is affordable with this budget.")

    def show_destinations(self):
        print(f"\n{'Destination':<12}{'Region':<30}{'Category':<19}Transport")
        for d in self.planner.list_destinations():
            print(f"{d.name:<12}{d.region:<30}{d.category:<19}{', '.join(d.transport_types)}")
        print(f"\n{self.planner.disclaimer}")


def main():
    try:
        app = SmartLifePlanner()
    except DataError as error:
        print(f"Cannot start: {error}")
        return 1
    app.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
