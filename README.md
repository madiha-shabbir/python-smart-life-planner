<p align="center"><img src="assets/banner.svg" alt="Smart Life Planner banner" width="100%"></p>

<p align="center">
  <a href="https://madiha-shabbir.github.io/python-smart-life-planner/preview.html"><img src="https://img.shields.io/badge/Live%20Demo-Open%20Preview-16a34a?style=for-the-badge&logo=githubpages&logoColor=white" alt="Live Demo"></a>
</p>

<p align="center">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=20&pause=1200&color=2563EB&center=true&vCenter=true&width=720&lines=Plan+smarter.+Spend+better.;Pakistan+Trip+Planner;Monthly+Budget+Manager;Verified+alternatives+%7C+PDF+reports" alt="typing animation">
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white">
  <img alt="Tests" src="https://img.shields.io/badge/tests-pytest-0A9EDC?logo=pytest&logoColor=white">
  <img alt="PDF" src="https://img.shields.io/badge/PDF-reportlab-red">
  <img alt="Author" src="https://img.shields.io/badge/author-Madiha%20Shabbir-7c3aed">
</p>

# Smart Life Planner: Pakistan Trip Planner and Monthly Budget Manager

**Author:** Madiha Shabbir | **Project type:** Individual Python project | **Python:** 3.10+ | **Testing:** Pytest

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Features](#2-features)
3. [Folder Structure](#3-folder-structure)
4. [Module 1: Pakistan Trip Planner](#4-module-1-pakistan-trip-planner)
5. [Module 2: Monthly Budget Manager](#5-module-2-monthly-budget-manager)
6. [UML Class Diagram](#6-uml-class-diagram)
7. [OOP Classes and Responsibilities](#7-oop-classes-and-responsibilities)
8. [Collections and Python Concepts](#8-collections-and-python-concepts)
9. [Validation and Edge Cases](#9-validation-and-edge-cases)
10. [Data Persistence](#10-data-persistence)
11. [PDF Reports](#11-pdf-reports)
12. [Installation and Running](#12-installation-and-running)
13. [Sample Execution](#13-sample-execution)
14. [Testing](#14-testing)
15. [Developer Configuration](#15-developer-configuration)
16. [Author](#16-author)

## 1. Project Overview

Trip planning means estimating transport, rooms, food, activities and emergency money separately, and a plan that looks affordable can fail once everything is added. Monthly spending has the same problem: planned amounts and real expenses drift apart without notice.

**Smart Life Planner** solves both. It calculates a complete trip cost, says whether the budget is enough, and when it is not, calculates alternatives that really fit. It also manages household or personal monthly budgets, savings and overspending, saves records as JSON and exports PDF reports.

<p align="center"><img src="assets/overview.svg" alt="project overview" width="100%"></p>

> **Project status:** the Trip Planner is wired into the menu in `main.py`. The Monthly Budget Manager, optimizer, report generator and PDF generator are complete classes with tests, while main-menu options 2 and 3 currently print a "later part" message.

## 2. Features

| Area | What the application does |
|---|---|
| Trip inputs | Budget, travellers, departure city, days, nights (separate), travel category, transport and accommodation preference, destination or destination type |
| Destinations | 9 destinations in `data/destinations.json`: Murree, Nathiagali, Swat, Kalam, Hunza, Skardu, Naran, Lahore, Islamabad |
| Cost calculation | Transportation, rooms (ceiling), accommodation, food, activities, miscellaneous, 10% emergency allowance, total, cost per person |
| Feasibility | Within Budget, Exactly Within Budget, Over Budget, with remaining balance or shortage |
| Optimization | Calculated alternatives: more budget, fewer travellers, shorter duration, other destination, other preferences, ranked |
| Safe changes | `TripPlanSession`: propose, review, confirm or cancel; cancelled changes never overwrite the confirmed plan |
| Itinerary | `ItineraryGenerator` builds a day-wise itinerary for the chosen days and nights |
| Budget manager | Home & Kitchen and Personal Finance budgets, custom categories, planned amounts, expense add/update/delete |
| Budget results | Totals, remaining balance, savings and savings %, category and overall overspending, unallocated amount |
| Persistence | JSON load/save with safe handling of missing, empty and corrupted files |
| PDF reports | reportlab trip and monthly PDFs with page numbers and developer footer, only after confirmation |
| Testing | 59 Pytest test cases covering calculations, boundaries, files and PDFs |

## 3. Folder Structure

```text
python-smart-life-planner/
|-- main.py                         SmartLifePlanner menu application
|-- config/
|   |-- developer.json              developer name, GitHub username, email
|-- models/
|   |-- destination.py  expense.py  trip.py  budget.py
|-- services/
|   |-- trip_planner.py  trip_calculator.py  feasibility_checker.py
|   |-- trip_optimizer.py  itinerary_generator.py
|   |-- budget_manager.py  report_generator.py
|-- utils/
|   |-- validators.py  calculations.py  data_manager.py
|-- pdf/
|   |-- pdf_generator.py
|-- data/
|   |-- destinations.json  trips.json  budgets.json  reports_index.json
|-- reports/
|   |-- .gitkeep
|-- tests/
|   |-- test_trip_planner.py  test_trip_calculator.py  test_feasibility_checker.py
|   |-- test_trip_optimizer.py  test_budget_manager.py  test_validators.py
|   |-- test_data_manager.py  test_pdf_generator.py
|-- assets/                         README images only (extra folder)
|-- requirements.txt
|-- .gitignore
|-- README.md
```

> `assets/` is an extra folder used only for README images. It does not change the required structure.

## 4. Module 1: Pakistan Trip Planner

### How it works

1. Destination records are loaded from `data/destinations.json`.
2. Inputs are validated. Days and nights are separate and a zero-night trip is allowed.
3. `TripCostCalculator` computes each cost line.
4. `TripFeasibilityChecker` compares the full total with the budget.
5. If the plan is over budget, `TripOptimizer` recalculates alternatives with the normal planner. Nothing is hardcoded and an alternative is shown only if its complete cost fits the budget.
6. `TripPlanSession` lets the user review and confirm or cancel any change.

<p align="center"><img src="assets/trip_flow.svg" alt="trip planner flow" width="80%"></p>

### Calculation rules

| Item | Formula |
|---|---|
| Transportation | cost per person × travellers |
| Rooms | ceiling(travellers ÷ room capacity) |
| Accommodation | room cost per night × rooms × nights (0 when nights = 0) |
| Food | food per person per day × travellers × days |
| Activities and miscellaneous | from destination data |
| Emergency allowance | 10% of the subtotal (`EMERGENCY_PERCENT`) |
| Total | subtotal + emergency allowance |
| Cost per person | total ÷ travellers |
| Remaining or shortage | budget − total |

**Limits:** up to 50 travellers, up to 30 days, budget up to PKR 100,000,000. Nights must be between 0 and days.

**Estimates only:** all costs in `data/destinations.json` are **estimates in PKR and are not guaranteed market prices**.

### Live cost chart

<p align="center"><img src="assets/cost_chart.svg" alt="animated cost chart" width="90%"></p>

### Optimization approach

| Alternative | What is calculated |
|---|---|
| Increase budget | Minimum amount needed and the additional budget |
| Reduce travellers | Maximum travellers that fit the budget |
| Reduce duration | Feasible days and nights |
| Change destination | Other destinations with the same constraints |
| Adjust preferences | Transport, accommodation and category options |
| Rank | Affordability, destination preference, travellers kept, days kept, remaining budget |

### Methods

| Class | Methods and purpose |
|---|---|
| `TripPlanner` | `create_trip`, `evaluate`, `modify_trip`, `compare_destinations`, `find_destination` |
| `TripCostCalculator` | `calculate(trip)` returns a `CostBreakdown` |
| `TripFeasibilityChecker` | `check`, `check_trip` return status, remaining and shortage |
| `TripOptimizer` | `budget_increase`, `reduce_travellers`, `reduce_duration`, `change_destination`, `adjust_preferences`, `adjust_category`, `rank`, `analyse` |
| `TripPlanSession` | `propose_trip`, `propose_changes`, `review`, `confirm`, `cancel` |
| `ItineraryGenerator` | `generate(trip)` creates `ItineraryDay` records |

## 5. Module 2: Monthly Budget Manager

### How it works

1. Create a budget with a total amount, month (`YYYY-MM`) and type.
2. Set planned amounts for the default categories or add custom ones.
3. Record, update and delete actual expenses (unique IDs, dates inside the budget month).
4. Read totals, remaining balance, savings, savings % and overspending.
5. Confirm and export a PDF report.

<p align="center"><img src="assets/budget_flow.svg" alt="budget manager flow" width="80%"></p>

| Budget type | Default categories |
|---|---|
| Home & Kitchen | Grocery, electricity, gas, water, internet, rent, kitchen supplies, medical, transportation, emergency savings, other |
| Personal Finance | Cosmetics and personal care, fitness and gym, health and medical, shopping, clothing, food and restaurants, transportation, education, entertainment, investments and savings, other |

**Rules:** total above zero; no negative amounts; unique category names and expense IDs; a category is overspent when actual is greater than planned; savings = total − actual; savings % = savings ÷ total × 100.

### Live planned vs actual chart

<p align="center"><img src="assets/budget_chart.svg" alt="animated budget chart" width="90%"></p>

### Methods

| Class | Methods and purpose |
|---|---|
| `Expense` | One expense: ID, category, description, amount, date; `update`, `to_dict`, `from_dict` |
| `Budget` | `add_category`, `update_category`, `remove_category`, `set_planned`, `add_expense`, `update_expense`, `delete_expense`, `category_summaries`, `summary` |
| `MonthlyBudgetManager` | Manages budgets: `create_budget`, `select_budget`, category and expense operations, `recent_activity`, `to_list`, `load_list` |

## 6. UML Class Diagram

A **class diagram** fits this project because the code is built from classes with clear responsibilities. Inheritance is used only for custom exceptions and the PDF footer canvas. `ReportGenerator` uses `PDFReportGenerator` through composition.

<p align="center"><img src="assets/uml_diagram.svg" alt="UML class diagram" width="100%"></p>

## 7. OOP Classes and Responsibilities

| Class | File | Responsibility |
|---|---|---|
| `SmartLifePlanner` | `main.py` | Main menu, prompts, display |
| `Destination` | `models/destination.py` | Destination data and costs per travel category |
| `Trip`, `CostBreakdown` | `models/trip.py` | Validated trip inputs and cost lines |
| `Expense` | `models/expense.py` | One expense record |
| `Budget`, `BudgetSummary` | `models/budget.py` | Categories, expenses, totals, savings |
| `TripPlanner`, `TripPlanSession` | `services/trip_planner.py` | Evaluation, comparison, confirm/cancel changes |
| `TripCostCalculator` | `services/trip_calculator.py` | Cost maths |
| `TripFeasibilityChecker` | `services/feasibility_checker.py` | Budget status |
| `TripOptimizer` | `services/trip_optimizer.py` | Verified alternatives and ranking |
| `ItineraryGenerator` | `services/itinerary_generator.py` | Day-wise itinerary |
| `MonthlyBudgetManager` | `services/budget_manager.py` | Budget operations and activity history |
| `ReportGenerator` | `services/report_generator.py` | Report data, confirmation check, unique file names |
| `PDFReportGenerator` | `pdf/pdf_generator.py` | reportlab PDF layout and footer |
| `DataManager` | `utils/data_manager.py` | JSON files and developer config |

Encapsulation is used through private attributes with read-only properties (for example in `Destination`, `Trip`, `Expense`, `Budget`).

## 8. Collections and Python Concepts

| `collections` type | Where | Why |
|---|---|---|
| `Counter` | `Budget.actual_by_category` | Sum actual spending per category |
| `defaultdict(list)` | `Budget.expenses_by_category` | Group expenses by category |
| `namedtuple` | `CategorySummary`, `Activity` | Lightweight structured records |
| `deque(maxlen=10)` | `MonthlyBudgetManager` | Keep recent activity only |

Other concepts used: variables and data types, conditions and loops, reusable functions (`utils/calculations.py`), string formatting (`format_pkr`), lists, dictionaries, sets and tuples, comprehensions, file handling, exception handling with custom exceptions, dataclasses, properties and inheritance.

## 9. Validation and Edge Cases

| Area | Handled cases |
|---|---|
| Trip inputs | Empty, non-numeric, zero, negative budget, travellers, days; negative nights; nights greater than days; unknown destination, category, transport, stay; maximum limits |
| Trip money | Exact budget, 1 PKR below/above, emergency allowance tipping the plan over, multiple rooms, zero-night trip, one traveller |
| Changes | Repeated changes, several parameters at once, cancel keeps old plan, confirm saves |
| Budget | Zero or negative total, negative planned amount, planned above total, duplicate category or expense ID, missing or unknown expense, empty expense list, zero savings, wrong month |
| Files | Missing, empty, invalid or corrupted JSON, missing reports folder, duplicate report names |
| PDF | Report refused before confirmation, invalid report data, existing files never overwritten |

Errors are shown as clear messages and the program does not crash. Typing `cancel` at a trip prompt stops planning without changing the previous plan.

## 10. Data Persistence

| File | Content |
|---|---|
| `data/destinations.json` | Destination database and cost estimates |
| `data/trips.json` | Confirmed trip plans |
| `data/budgets.json` | Monthly budgets and expenses |
| `data/reports_index.json` | References to generated reports |
| `config/developer.json` | Developer information for PDF footers |

`DataManager` loads data at start, creates empty records when files are missing, and backs up corrupted collections instead of crashing. Storage code is separate from application logic.

## 11. PDF Reports

Reports are created with **reportlab** only after the user confirms a plan or budget. Each page has a page number and a footer with the developer name, GitHub username and email. File names are unique, so old reports are never overwritten.

| Trip report | Monthly budget report |
|---|---|
| Heading, title, date, unique report ID | Heading, title, month, date, unique report ID |
| Destination, city, travellers, days, nights, preferences | Budget type and total available amount |
| Cost breakdown, total, cost per person | Category planned, actual and difference |
| Budget, remaining or shortage, feasibility | Totals, remaining, savings, savings % |
| Day-wise itinerary | Overspent categories and unallocated amount |

**Sample PDF pages** (generated by the application):

<p align="center">
  <img src="assets/pdf_trip_page1.png" alt="trip PDF page 1" width="32%">
  <img src="assets/pdf_trip_itinerary.png" alt="trip PDF itinerary" width="32%">
  <img src="assets/pdf_budget_page1.png" alt="budget PDF page 1" width="32%">
</p>

> The footer in these screenshots shows the placeholder GitHub username and email from the template. After you edit `config/developer.json`, your own details appear.

## 12. Installation and Running

**Requirements:** Python 3.10+

```bash
git clone https://github.com/[YOUR-GITHUB-USERNAME]/python-smart-life-planner.git
cd python-smart-life-planner
pip install -r requirements.txt
python main.py          # alternatives: python3 main.py  |  py main.py
```

`requirements.txt` contains `pytest` and `reportlab`.

**Menu:**

```text
MAIN MENU
  1. Pakistan Trip Planner
  2. Monthly Budget Manager
  3. View Previous Reports
  4. Developer Information
  5. Exit
```

## 13. Sample Execution

All outputs below are real outputs of this project.

**Trip within budget** (Hunza, 4 travellers, 5 days, 4 nights, PKR 400,000)

```text
Destination : Hunza (Gilgit-Baltistan, Mountains)
From        : Lahore
Travellers  : 4
Duration    : 5 day(s), 4 night(s)
Category    : Standard
Transport   : Car    Stay: Hotel
Rooms       : 2 (capacity 3 per room)
----------------------------------------------------------
Transportation                                  PKR 78,000
Accommodation                                  PKR 144,000
Food                                            PKR 84,000
Activities                                      PKR 24,000
Miscellaneous                                    PKR 5,000
Emergency allowance (10%)                       PKR 33,500
----------------------------------------------------------
TOTAL ESTIMATED COST                           PKR 368,500
Cost per person                                 PKR 92,125
Available budget                               PKR 400,000
Remaining budget                                PKR 31,500
Status      : Within Budget
```

**Same trip over budget** (PKR 100,000)

```text
TOTAL ESTIMATED COST                           PKR 368,500
Cost per person                                 PKR 92,125
Available budget                               PKR 100,000
Shortage                                       PKR 268,500
Status      : Over Budget
```

**Comparing destinations by type** (Mountains, 2 travellers, 3 days, 2 nights, PKR 150,000, Budget category)

```text
Destination Category                Total cost  Status
Murree      Mountains               PKR 30,580  Within Budget
Nathiagali  Mountains               PKR 35,090  Within Budget
Hunza       Mountains               PKR 59,180  Within Budget
Skardu      Mountains               PKR 64,460  Within Budget
```

**Invalid inputs**

```text
Available budget in PKR:   Error: Budget must be greater than zero.
Available budget in PKR:   Error: Budget must be a number.
Number of nights (0 to 3):   Error: Nights cannot be greater than days.
```

**Zero-night trip** (Lahore, 2 travellers, 1 day, Budget category)

```text
Rooms       : none needed (zero-night trip)
Accommodation                                        PKR 0
TOTAL ESTIMATED COST                            PKR 11,110
Status      : Within Budget
```

**Monthly Budget Manager** (Home & Kitchen, 2026-11, total PKR 100,000; planned Grocery 30,000, Electricity 15,000, Rent 40,000)

```text
total_planned=85000.0  total_actual=84000.0  remaining_balance=16000.0
savings=16000.0  savings_percentage=16.0  unallocated=15000.0
overspent: Grocery planned=30000.0 actual=32000.0 difference=-2000.0
Error: Expense ID '3' already exists.
Error: Monthly budget must be greater than zero.
Error: Expense '99' does not exist.
```

## 14. Testing

```bash
pip install -r requirements.txt
pytest -v
```

<p align="center"><img src="assets/tests_table.svg" alt="test overview table" width="100%"></p>

**Test types:** valid, invalid, edge and boundary inputs; `pytest.mark.parametrize` for input scenarios; fixtures for reusable data; `tmp_path` for file and PDF tests, so real user data is never modified.

| # | Scenario | Expected result |
|---|---|---|
| 1 | Rooms for travellers above room capacity | Ceiling division |
| 2 | Zero-night trip | Accommodation = 0 |
| 3 | Budget equal to total | Exactly Within Budget |
| 4 | Budget below total | Over Budget with shortage |
| 5 | Unknown destination, nights greater than days | `ValidationError` |
| 6 | Cancel a proposed change | Confirmed plan unchanged |
| 7 | Confirm a proposed change | Costs recalculated and committed |
| 8 | Optimizer on over-budget plan | Only alternatives that fit the budget |
| 9 | Duplicate expense ID, wrong month, nonexistent expense | `BudgetError` |
| 10 | No expenses | Savings = total, savings % = 100 |
| 11 | Corrupted or missing JSON | Safe defaults, backup of corrupted file |
| 12 | Invalid developer config or email | Rejected |
| 13 | PDF without confirmation | `ReportError` |
| 14 | PDF written twice to the same path | `FileExistsError`, original kept |
| 15 | PDF contents | GitHub username and email present |

**Result:** 59 test cases in 8 files, all passing (0 failed). Run `pytest -v` to reproduce.

## 15. Developer Configuration

Edit `config/developer.json` before generating PDFs:

```json
{
  "developer_name": "Madiha Shabbir",
  "github_username": "https://github.com/madiha-shabbir",
  "email": "abrishzaisha@gmail.com"
}
```

Use your real GitHub username and an email you are comfortable publishing. Never store passwords or API keys.

## 16. Author

**Madiha Shabbir**
https://github.com/madiha-shabbir
