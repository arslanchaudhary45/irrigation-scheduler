# Irrigation Scheduler

Create irrigation schedules based on crop type, field size, and recorded watering history. Data is stored in `irrigation.json` next to the code.
Use it from the command line or from the web app below.

## Web app

```bash
cd irrigation-scheduler
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000 in your browser. The web app has the same
features as the command line: add, list, edit and delete every record type,
plus the dashboard statistics. Set the `PORT` environment variable to run
on a different port.

## Setup

```bash
cd irrigation-scheduler
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Requirements

- Python 3.12+
- Flask (for the web app only; see `requirements.txt`)

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests in `tests/` cover the service layer in `irrigation_scheduler.py`: adding,
editing and deleting records, validation errors and corrupted data files.

## Architecture

- `irrigation_scheduler.py` — the service layer: record rules, validation and storage
  (typed functions, `IrrigationError` on bad input). The `cmd_*` functions
  at the bottom are thin command-line wrappers around it.
- `app.py` — the Flask web UI: thin routes that validate HTTP input
  and call the service. No record rules live in the routes.
- `templates/` + `static/` — the web pages and the shared design
  system (same layout, colors and components as the other projects).
- `irrigation.json` — the data file (created on first use; shipped with
  a small set of clearly-marked demo records).

## Command line

```bash
cd irrigation-scheduler
python3 irrigation_scheduler.py --help
```

## Commands

### Fields

```bash
python3 irrigation_scheduler.py add-field --name <name> --crop <crop> --size_acres <size_acres> --soil_type <soil_type>
python3 irrigation_scheduler.py list-fields
python3 irrigation_scheduler.py edit-field 1 --name <new value>
python3 irrigation_scheduler.py delete-field 1
```

### Watering records

```bash
python3 irrigation_scheduler.py add-watering --field_id <field_id> --date <date> --litres <litres> --method <method>
python3 irrigation_scheduler.py list-waterings
python3 irrigation_scheduler.py edit-watering 1 --field_id <new value>
python3 irrigation_scheduler.py delete-watering 1
```

### Scheduled irrigations

```bash
python3 irrigation_scheduler.py add-schedule --field_id <field_id> --date <date> --litres <litres> --status <status>
python3 irrigation_scheduler.py list-schedules
python3 irrigation_scheduler.py edit-schedule 1 --field_id <new value>
python3 irrigation_scheduler.py delete-schedule 1
```

### Generate a schedule

```bash
python3 irrigation_scheduler.py generate 1 --days 30
python3 irrigation_scheduler.py generate 1 --days 14 --from-date 2026-11-27
python3 irrigation_scheduler.py mark-done 3
```

The schedule is rule-based: each crop has a watering interval and a water
need per acre (see `WATER_NEEDS` in `irrigation_scheduler.py` — wheat every
14 days at 25,000 L/acre, rice every 7 days at 40,000 L/acre, cotton/maize
every 10 days, sugarcane every 12, vegetables every 5). The first watering
is one interval after the last recorded watering, and the volume is field
size x litres-per-acre.


## Data

Records are saved in `irrigation.json` in this folder.
