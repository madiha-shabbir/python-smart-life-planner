"""Input validation helpers. Every function returns a clean value or raises ValidationError."""
import re
from datetime import datetime

MAX_TRAVELLERS = 50
MAX_DAYS = 30
MAX_BUDGET = 100_000_000

TRAVEL_CATEGORIES = ("Budget", "Standard", "Premium")
DESTINATION_TYPES = ("Mountains", "Historical Places", "Lakes & Nature", "Any")
BUDGET_TYPES = ("Home & Kitchen", "Personal Finance")
TRANSPORT_TYPES = ("Bus", "Car", "Flight")
ACCOMMODATION_TYPES = ("Guest House", "Hotel", "Resort")

_EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class ValidationError(ValueError):
    """Raised when user input is invalid."""


def _to_number(value, field):
    if isinstance(value, bool):
        raise ValidationError(f"{field} must be a number.")
    if isinstance(value, str):
        value = value.strip().replace(",", "")
        if value == "":
            raise ValidationError(f"{field} cannot be empty.")
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{field} must be a number.") from None
    if number != number or number in (float("inf"), float("-inf")):
        raise ValidationError(f"{field} must be a finite number.")
    return number


def _to_int(value, field):
    number = _to_number(value, field)
    if number != int(number):
        raise ValidationError(f"{field} must be a whole number.")
    return int(number)


def validate_budget(value):
    amount = _to_number(value, "Budget")
    if amount <= 0:
        raise ValidationError("Budget must be greater than zero.")
    if amount > MAX_BUDGET:
        raise ValidationError(f"Budget cannot exceed PKR {MAX_BUDGET:,}.")
    return amount


def validate_travellers(value):
    count = _to_int(value, "Number of travellers")
    if count <= 0:
        raise ValidationError("Travellers must be at least 1.")
    if count > MAX_TRAVELLERS:
        raise ValidationError(f"Maximum {MAX_TRAVELLERS} travellers supported.")
    return count


def validate_days(value):
    days = _to_int(value, "Number of days")
    if days <= 0:
        raise ValidationError("Days must be at least 1.")
    if days > MAX_DAYS:
        raise ValidationError(f"Maximum trip duration is {MAX_DAYS} days.")
    return days


def validate_nights(value, days):
    nights = _to_int(value, "Number of nights")
    if nights < 0:
        raise ValidationError("Nights cannot be negative.")
    if nights > days:
        raise ValidationError("Nights cannot be greater than days.")
    return nights


def validate_travel_category(value):
    text = str(value).strip().title()
    if text not in TRAVEL_CATEGORIES:
        raise ValidationError(f"Category must be one of: {', '.join(TRAVEL_CATEGORIES)}.")
    return text


def validate_destination_type(value):
    text = str(value).strip().lower()
    for item in DESTINATION_TYPES:
        if item.lower() == text:
            return item
    raise ValidationError(f"Destination type must be one of: {', '.join(DESTINATION_TYPES)}.")


def validate_budget_type(value):
    text = str(value).strip().lower()
    for item in BUDGET_TYPES:
        if item.lower() == text:
            return item
    raise ValidationError(f"Budget type must be one of: {', '.join(BUDGET_TYPES)}.")


def validate_menu_choice(value, valid_options):
    choice = str(value).strip()
    if choice not in {str(o) for o in valid_options}:
        raise ValidationError(f"Invalid option. Choose from: {', '.join(str(o) for o in valid_options)}.")
    return choice


def validate_choice(value, options, field):
    """Case-insensitive match against a list of allowed text options."""
    text = " ".join(str(value).split()) if value is not None else ""
    if not text:
        raise ValidationError(f"{field} cannot be empty.")
    for option in options:
        if option.lower() == text.lower():
            return option
    raise ValidationError(f"Unknown {field.lower()} '{text}'. Choose from: {', '.join(options)}.")


def validate_transport_preference(value):
    return validate_choice(value, TRANSPORT_TYPES, "Transportation preference")


def validate_accommodation_preference(value):
    return validate_choice(value, ACCOMMODATION_TYPES, "Accommodation preference")


def validate_departure_city(value):
    name = " ".join(str(value).split()) if value is not None else ""
    if not name:
        raise ValidationError("Departure city cannot be empty.")
    if len(name) > 40:
        raise ValidationError("Departure city is too long (max 40 characters).")
    if not re.fullmatch(r"[A-Za-z][A-Za-z .'\-]*", name):
        raise ValidationError("Departure city may contain only letters, spaces, . ' and -.")
    return name


def validate_amount(value, field="Amount", allow_zero=True):
    """For planned amounts and expenses: no negatives, optional zero."""
    amount = _to_number(value, field)
    if amount < 0:
        raise ValidationError(f"{field} cannot be negative.")
    if amount == 0 and not allow_zero:
        raise ValidationError(f"{field} must be greater than zero.")
    return amount


def validate_monthly_budget(value):
    amount = _to_number(value, "Monthly budget")
    if amount <= 0:
        raise ValidationError("Monthly budget must be greater than zero.")
    return amount


def validate_category_name(value):
    name = " ".join(str(value).split())
    if not name:
        raise ValidationError("Category name cannot be empty.")
    if len(name) > 40:
        raise ValidationError("Category name is too long (max 40 characters).")
    if not re.fullmatch(r"[A-Za-z0-9 &/\-]+", name):
        raise ValidationError("Category name may contain only letters, numbers, spaces, &, / and -.")
    return name


def validate_expense_id(value):
    text = str(value).strip() if value is not None else ""
    if not text:
        raise ValidationError("Expense ID is missing.")
    return text


def validate_date(value):
    text = str(value).strip()
    if not _DATE_PATTERN.match(text):
        raise ValidationError("Date must be in YYYY-MM-DD format.")
    try:
        datetime.strptime(text, "%Y-%m-%d")
    except ValueError:
        raise ValidationError("Date is not a real calendar date.") from None
    return text


def validate_email(value):
    text = str(value).strip() if value is not None else ""
    if not _EMAIL_PATTERN.match(text):
        raise ValidationError("Email address is invalid.")
    return text


def validate_developer_config(config):
    """Returns a validated developer dict or raises ValidationError."""
    if not isinstance(config, dict):
        raise ValidationError("Developer information is missing.")
    for key in ("developer_name", "github_username", "email"):
        if not str(config.get(key, "")).strip():
            raise ValidationError(f"Developer field '{key}' is missing.")
    return {
        "developer_name": str(config["developer_name"]).strip(),
        "github_username": str(config["github_username"]).strip(),
        "email": validate_email(config["email"]),
    }


def validate_budget_month(value):
    """Validate a monthly budget key in YYYY-MM format."""
    text = str(value).strip() if value is not None else ""
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", text):
        raise ValidationError("Budget month must use YYYY-MM format.")
    return text
