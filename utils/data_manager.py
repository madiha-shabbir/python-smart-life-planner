"""JSON persistence. Storage is kept separate from application logic."""
import json
import shutil
import uuid
from datetime import datetime
from pathlib import Path

from utils.validators import ValidationError, validate_developer_config


class DataError(Exception):
    """Raised when a data file cannot be used."""


# Values shipped in config/developer.json before the student edits it.
PLACEHOLDER_DEVELOPER = {"developer_name": "Your Name",
                         "github_username": "your-github-username",
                         "email": "your-email@example.com"}
MAX_SAVED_TRIPS = 50


def generate_id(prefix, now=None):
    """Unique readable ID, for example TRIP-20261127-143012-A1B2C3."""
    now = now or datetime.now()
    return f"{prefix}-{now:%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:6].upper()}"


def developer_is_placeholder(info):
    """True while config/developer.json still holds the template values."""
    return any(info.get(key) == value for key, value in PLACEHOLDER_DEVELOPER.items())


class DataManager:
    def __init__(self, base_dir=None):
        self.base_dir = Path(base_dir) if base_dir else Path(__file__).resolve().parent.parent
        self.data_dir = self.base_dir / "data"
        self.config_dir = self.base_dir / "config"
        self.reports_dir = self.base_dir / "reports"
        self.warnings = []          # messages about problems found while loading data

    # ---------- generic JSON helpers ----------
    @staticmethod
    def load_json(path, default=None):
        """Return parsed JSON, or `default` if file is missing, empty or corrupted."""
        path = Path(path)
        try:
            text = path.read_text(encoding="utf-8").strip()
        except OSError:
            return default
        if not text:
            return default
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return default

    @staticmethod
    def save_json(path, data):
        """Write JSON safely (temp file first, then replace). Returns True/False."""
        path = Path(path)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            temp = path.with_suffix(path.suffix + ".tmp")
            temp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
            temp.replace(path)
            return True
        except (OSError, TypeError):
            return False

    def ensure_reports_dir(self):
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        return self.reports_dir

    # ---------- safe list loading, backups and first-run setup ----------
    def take_warnings(self):
        """Return and clear the load warnings."""
        messages, self.warnings = self.warnings, []
        return messages

    def _backup_corrupted(self, path):
        """Keep a copy of an unreadable file so saving new data never destroys it."""
        backup = path.with_name(f"{path.stem}.corrupted-{datetime.now():%Y%m%d-%H%M%S}{path.suffix}")
        try:
            shutil.copy2(path, backup)
            return backup
        except OSError:
            return None

    def _load_collection(self, path, label):
        """Load a JSON list. Missing/empty file -> []. Corrupted file -> [] plus a backup and warning."""
        path = Path(path)
        if not path.exists():
            return []
        try:
            text = path.read_text(encoding="utf-8").strip()
        except OSError:
            self.warnings.append(f"The {label} file could not be read; starting with no {label}.")
            return []
        if not text:
            return []
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            data = None
        if not isinstance(data, list):
            backup = self._backup_corrupted(path)
            kept = f" A copy was kept as {backup.name}." if backup else ""
            self.warnings.append(f"The saved {label} file was corrupted, so the app started "
                                 f"with no {label}.{kept}")
            return []
        return data

    def initialize_data_files(self):
        """Create empty trips/budgets/report-index files when they are missing. Returns names created."""
        created = []
        for name in ("trips.json", "budgets.json", "reports_index.json"):
            path = self.data_dir / name
            if not path.exists() and self.save_json(path, []):
                created.append(name)
        return created

    def report_path(self, file_name):
        return self.reports_dir / Path(file_name).name

    # ---------- destinations ----------
    def load_destinations_raw(self):
        data = self.load_json(self.data_dir / "destinations.json", default=None)
        if not isinstance(data, dict) or not isinstance(data.get("destinations"), list):
            raise DataError("Destination data is missing or corrupted.")
        return data

    # ---------- trips ----------
    def load_trips(self):
        return [t for t in self._load_collection(self.data_dir / "trips.json", "trips")
                if isinstance(t, dict)]

    def save_trips(self, trips):
        return self.save_json(self.data_dir / "trips.json", trips)

    def append_trip(self, record, limit=MAX_SAVED_TRIPS):
        """Add one confirmed trip record, keeping only the newest `limit` records."""
        trips = self.load_trips()
        trips.append(record)
        return self.save_trips(trips[-limit:])

    # ---------- budgets ----------
    def load_budgets(self):
        return [b for b in self._load_collection(self.data_dir / "budgets.json", "budgets")
                if isinstance(b, dict)]

    def save_budgets(self, budgets):
        return self.save_json(self.data_dir / "budgets.json", budgets)

    # ---------- report references ----------
    def load_report_index(self):
        return [r for r in self._load_collection(self.data_dir / "reports_index.json",
                                                 "report history") if isinstance(r, dict)]

    def add_report_reference(self, reference):
        index = self.load_report_index()
        index.append(reference)
        return self.save_json(self.data_dir / "reports_index.json", index)

    # ---------- developer config ----------
    def load_developer_config(self):
        raw = self.load_json(self.config_dir / "developer.json", default=None)
        try:
            return validate_developer_config(raw)
        except ValidationError as error:
            raise DataError(f"Developer configuration problem: {error}") from None
