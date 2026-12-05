#!/usr/bin/env python3
"""Irrigation Scheduler — Create irrigation schedules based on crop type, field size, and recorded watering history.

Architecture
------------
This module is the **service layer**: pure functions that own the data
and the rules (``load_data`` / ``save_data`` plus one add/list/update/
delete set per record type). They raise :class:`IrrigationError` on bad input or a
missing record instead of printing or exiting, so the command-line app
and the Flask web app (``app.py``) can both use them.

The ``cmd_*`` functions at the bottom are the thin command-line
wrappers: they turn parsed arguments into service calls and print the
results. ``app.py`` does the same for HTTP requests.

Records are stored in ``irrigation.json`` next to this file. Standard
library only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, datetime

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "irrigation.json")


class IrrigationError(ValueError):
    """Raised when a irrigation scheduler operation is invalid (bad input, missing record)."""


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------

def load_data() -> dict:
    """Load the whole store from :data:`DATA_FILE`.

    Returns an empty store when the file does not exist yet, and also
    when it is corrupted (a warning is printed to stderr in that case).
    """
    if not os.path.exists(DATA_FILE):
        return {"fields": [], "waterings": [], "schedules": []}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            print(f"Warning: {DATA_FILE} is corrupted; starting with an "
                  "empty store.", file=sys.stderr)
            return {"fields": [], "waterings": [], "schedules": []}
    if not isinstance(data, dict):
        return {"fields": [], "waterings": [], "schedules": []}
    data.setdefault("fields", [])
    data.setdefault("waterings", [])
    data.setdefault("schedules", [])
    return data


def save_data(data: dict) -> None:
    """Persist ``data`` to :data:`DATA_FILE` as indented JSON."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Pure helpers (no I/O)
# ---------------------------------------------------------------------------

def parse_date(value: str, name: str = "date") -> date:
    """Parse a ``YYYY-MM-DD`` string into a :class:`datetime.date`.

    Raises :class:`IrrigationError` on bad input.
    """
    try:
        return datetime.strptime(str(value), "%Y-%m-%d").date()
    except ValueError:
        raise IrrigationError(f"invalid {name} {value!r}: expected YYYY-MM-DD")


def next_id(items: list[dict]) -> int:
    """Return the next free id for ``items``."""
    return max((t["id"] for t in items), default=0) + 1


def find_item(items: list[dict], item_id: int) -> dict | None:
    """Return the record with ``item_id``, or ``None`` when missing."""
    for item in items:
        if item["id"] == item_id:
            return item
    return None


def _req_str(value: object, label: str) -> str:
    """Require a non-blank string; raise :class:`IrrigationError` otherwise."""
    text = str(value or '').strip()
    if not text:
        raise IrrigationError(f"{label} is required.")
    return text


def _opt_str(value: object) -> str | None:
    """Return a stripped string, or ``None`` when blank."""
    text = str(value or '').strip()
    return text or None


def _to_float(value: object, label: str) -> float:
    """Coerce ``value`` to a float >= 0; raise :class:`IrrigationError` otherwise."""
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        raise IrrigationError(f"{label} must be a number, got {value!r}.")
    if number < 0:
        raise IrrigationError(f"{label} cannot be negative.")
    return number


def _to_float_any(value: object, label: str) -> float:
    """Coerce ``value`` to a float (negatives allowed); raise :class:`IrrigationError` otherwise."""
    try:
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        raise IrrigationError(f"{label} must be a number, got {value!r}.")


def _to_int(value: object, label: str) -> int:
    """Coerce ``value`` to an int >= 0; raise :class:`IrrigationError` otherwise."""
    try:
        number = int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        raise IrrigationError(f"{label} must be a whole number, got {value!r}.")
    if number < 0:
        raise IrrigationError(f"{label} cannot be negative.")
    return number


def _to_date(value: object, label: str = "date") -> date | None:
    """Coerce ``value`` to a date (or ``None`` when blank)."""
    if value is None or str(value).strip() == '':
        return None
    if isinstance(value, date):
        return value
    return parse_date(str(value), label)


# ---------------------------------------------------------------------------
# Fields
# ---------------------------------------------------------------------------

def add_field(name: str = "", crop: str = "", size_acres: float | None = None, soil_type: str = "") -> dict:
    """Create a field, persist it and return it.

    Raises :class:`IrrigationError` on invalid input.
    """
    name = _req_str(name, "Field name")
    crop = str(crop or "").strip()
    if crop not in ('wheat', 'rice', 'cotton', 'maize', 'sugarcane', 'vegetables'):
        raise IrrigationError(f"Invalid crop {crop!r}: "
                        f"expected one of wheat, rice, cotton, maize, sugarcane, vegetables.")
    size_acres = _to_float(size_acres, "Size (acres)")
    soil_type = str(soil_type or "").strip()
    if soil_type not in ('loamy', 'clay', 'sandy', 'silt'):
        raise IrrigationError(f"Invalid soil type {soil_type!r}: "
                        f"expected one of loamy, clay, sandy, silt.")
    data = load_data()
    record = {
        "id": next_id(data["fields"]),
        "name": name,
        "crop": crop,
        "size_acres": size_acres,
        "soil_type": soil_type,
        "created": date.today().isoformat(),
    }
    data["fields"].append(record)
    save_data(data)
    return record


def list_fields() -> list[dict]:
    """Return all fields, newest first by id."""
    return sorted(load_data()["fields"], key=lambda r: r["id"], reverse=True)


def get_field(field_id: int) -> dict | None:
    """Return the field with ``field_id``, or ``None``."""
    return find_item(load_data()["fields"], field_id)


def update_field(field_id: int, name: str | None = None, crop: str | None = None, size_acres: float | None = None, soil_type: str | None = None) -> tuple[dict, list[str]]:
    """Update a field and return ``(record, changed)``.

    Raises :class:`IrrigationError` when the field is missing, nothing
    changes, or a value is invalid.
    """
    data = load_data()
    record = find_item(data["fields"], field_id)
    if record is None:
        raise IrrigationError(f"No field with id {field_id}.")
    changed: list[str] = []
    if name is not None:
        name = _req_str(name, "Field name")
        record["name"] = name
        changed.append("Field name")
    if crop is not None:
        crop = str(crop or "").strip()
        if crop not in ('wheat', 'rice', 'cotton', 'maize', 'sugarcane', 'vegetables'):
            raise IrrigationError(f"Invalid crop {crop!r}: "
                            f"expected one of wheat, rice, cotton, maize, sugarcane, vegetables.")
        record["crop"] = crop
        changed.append("Crop")
    if size_acres is not None:
        size_acres = _to_float(size_acres, "Size (acres)")
        record["size_acres"] = size_acres
        changed.append("Size (acres)")
    if soil_type is not None:
        soil_type = str(soil_type or "").strip()
        if soil_type not in ('loamy', 'clay', 'sandy', 'silt'):
            raise IrrigationError(f"Invalid soil type {soil_type!r}: "
                            f"expected one of loamy, clay, sandy, silt.")
        record["soil_type"] = soil_type
        changed.append("Soil type")
    if not changed:
        raise IrrigationError("Nothing to change — pass at least one field to update.")
    save_data(data)
    return record, changed


def delete_field(field_id: int) -> dict:
    """Delete a field and return it.

    Raises :class:`IrrigationError` when the field is missing.
    """
    data = load_data()
    record = find_item(data["fields"], field_id)
    if record is None:
        raise IrrigationError(f"No field with id {field_id}.")
    data["fields"].remove(record)
    save_data(data)
    return record


# ---------------------------------------------------------------------------
# Watering records
# ---------------------------------------------------------------------------

def add_watering(field_id: int | None = None, date: date | str | None = None, litres: float | None = None, method: str = "") -> dict:
    """Create a watering, persist it and return it.

    Raises :class:`IrrigationError` on invalid input.
    """
    field_id = _to_int(field_id, "Field")
    _data_fk = load_data()
    if find_item(_data_fk["fields"], field_id) is None:
        raise IrrigationError(f"No field with id {field_id}.")
    _d = _to_date(date, "Date")
    if _d is None:
        raise IrrigationError(f"Date is required.")
    date = _d
    litres = _to_float(litres, "Water (litres)")
    method = str(method or "").strip()
    if method not in ('flood', 'drip', 'sprinkler', 'rain'):
        raise IrrigationError(f"Invalid method {method!r}: "
                        f"expected one of flood, drip, sprinkler, rain.")
    data = load_data()
    record = {
        "id": next_id(data["waterings"]),
        "field_id": field_id,
        "date": date.isoformat() if date else None,
        "litres": litres,
        "method": method,
        "created": date.today().isoformat(),
    }
    data["waterings"].append(record)
    save_data(data)
    return record


def list_waterings() -> list[dict]:
    """Return all waterings, newest first by id."""
    return sorted(load_data()["waterings"], key=lambda r: r["id"], reverse=True)


def get_watering(watering_id: int) -> dict | None:
    """Return the watering with ``watering_id``, or ``None``."""
    return find_item(load_data()["waterings"], watering_id)


def update_watering(watering_id: int, field_id: int | None = None, date: date | str | None | None = None, clear_date: bool = False, litres: float | None = None, method: str | None = None) -> tuple[dict, list[str]]:
    """Update a watering and return ``(record, changed)``.

    Raises :class:`IrrigationError` when the watering is missing, nothing
    changes, or a value is invalid.
    """
    data = load_data()
    record = find_item(data["waterings"], watering_id)
    if record is None:
        raise IrrigationError(f"No watering with id {watering_id}.")
    changed: list[str] = []
    if field_id is not None:
        field_id = _to_int(field_id, "Field")
        _data_fk = load_data()
        if find_item(_data_fk["fields"], field_id) is None:
            raise IrrigationError(f"No field with id {field_id}.")
        record["field_id"] = field_id
        changed.append("Field")
    if date is not None:
        _d = _to_date(date, "Date")
        if _d is None:
            raise IrrigationError(f"Date is required.")
        date = _d
        record["date"] = date.isoformat() if date else None
        changed.append("Date")
    if clear_date:
        record["date"] = None
        changed.append("Date cleared")
    if litres is not None:
        litres = _to_float(litres, "Water (litres)")
        record["litres"] = litres
        changed.append("Water (litres)")
    if method is not None:
        method = str(method or "").strip()
        if method not in ('flood', 'drip', 'sprinkler', 'rain'):
            raise IrrigationError(f"Invalid method {method!r}: "
                            f"expected one of flood, drip, sprinkler, rain.")
        record["method"] = method
        changed.append("Method")
    if not changed:
        raise IrrigationError("Nothing to change — pass at least one field to update.")
    save_data(data)
    return record, changed


def delete_watering(watering_id: int) -> dict:
    """Delete a watering and return it.

    Raises :class:`IrrigationError` when the watering is missing.
    """
    data = load_data()
    record = find_item(data["waterings"], watering_id)
    if record is None:
        raise IrrigationError(f"No watering with id {watering_id}.")
    data["waterings"].remove(record)
    save_data(data)
    return record


# ---------------------------------------------------------------------------
# Scheduled irrigations
# ---------------------------------------------------------------------------

def add_schedule(field_id: int | None = None, date: date | str | None = None, litres: float | None = None, status: str = "") -> dict:
    """Create a schedule, persist it and return it.

    Raises :class:`IrrigationError` on invalid input.
    """
    field_id = _to_int(field_id, "Field")
    _data_fk = load_data()
    if find_item(_data_fk["fields"], field_id) is None:
        raise IrrigationError(f"No field with id {field_id}.")
    _d = _to_date(date, "Scheduled date")
    if _d is None:
        raise IrrigationError(f"Scheduled date is required.")
    date = _d
    litres = _to_float(litres, "Water (litres)")
    status = str(status or "").strip()
    if status not in ('pending', 'done', 'skipped'):
        raise IrrigationError(f"Invalid status {status!r}: "
                        f"expected one of pending, done, skipped.")
    data = load_data()
    record = {
        "id": next_id(data["schedules"]),
        "field_id": field_id,
        "date": date.isoformat() if date else None,
        "litres": litres,
        "status": status,
        "created": date.today().isoformat(),
    }
    data["schedules"].append(record)
    save_data(data)
    return record


def list_schedules() -> list[dict]:
    """Return all schedules, newest first by id."""
    return sorted(load_data()["schedules"], key=lambda r: r["id"], reverse=True)


def get_schedule(schedule_id: int) -> dict | None:
    """Return the schedule with ``schedule_id``, or ``None``."""
    return find_item(load_data()["schedules"], schedule_id)


def update_schedule(schedule_id: int, field_id: int | None = None, date: date | str | None | None = None, clear_date: bool = False, litres: float | None = None, status: str | None = None) -> tuple[dict, list[str]]:
    """Update a schedule and return ``(record, changed)``.

    Raises :class:`IrrigationError` when the schedule is missing, nothing
    changes, or a value is invalid.
    """
    data = load_data()
    record = find_item(data["schedules"], schedule_id)
    if record is None:
        raise IrrigationError(f"No schedule with id {schedule_id}.")
    changed: list[str] = []
    if field_id is not None:
        field_id = _to_int(field_id, "Field")
        _data_fk = load_data()
        if find_item(_data_fk["fields"], field_id) is None:
            raise IrrigationError(f"No field with id {field_id}.")
        record["field_id"] = field_id
        changed.append("Field")
    if date is not None:
        _d = _to_date(date, "Scheduled date")
        if _d is None:
            raise IrrigationError(f"Scheduled date is required.")
        date = _d
        record["date"] = date.isoformat() if date else None
        changed.append("Scheduled date")
    if clear_date:
        record["date"] = None
        changed.append("Scheduled date cleared")
    if litres is not None:
        litres = _to_float(litres, "Water (litres)")
        record["litres"] = litres
        changed.append("Water (litres)")
    if status is not None:
        status = str(status or "").strip()
        if status not in ('pending', 'done', 'skipped'):
            raise IrrigationError(f"Invalid status {status!r}: "
                            f"expected one of pending, done, skipped.")
        record["status"] = status
        changed.append("Status")
    if not changed:
        raise IrrigationError("Nothing to change — pass at least one field to update.")
    save_data(data)
    return record, changed


def delete_schedule(schedule_id: int) -> dict:
    """Delete a schedule and return it.

    Raises :class:`IrrigationError` when the schedule is missing.
    """
    data = load_data()
    record = find_item(data["schedules"], schedule_id)
    if record is None:
        raise IrrigationError(f"No schedule with id {schedule_id}.")
    data["schedules"].remove(record)
    save_data(data)
    return record



# Rule-based watering needs per crop: interval between waterings and
# litres of water needed per acre per watering. These are standard
# agronomy rules of thumb for Punjab, Pakistan — adjust to your soil
# and season.
WATER_NEEDS: dict[str, dict[str, float]] = {
    "wheat": {"interval_days": 14, "litres_per_acre": 25000.0},
    "rice": {"interval_days": 7, "litres_per_acre": 40000.0},
    "cotton": {"interval_days": 10, "litres_per_acre": 30000.0},
    "maize": {"interval_days": 10, "litres_per_acre": 28000.0},
    "sugarcane": {"interval_days": 12, "litres_per_acre": 35000.0},
    "vegetables": {"interval_days": 5, "litres_per_acre": 20000.0},
}


def last_watering(field_id: int) -> dict | None:
    """Return the most recent watering record for a field, or ``None``."""
    records = [w for w in load_data()["waterings"] if w["field_id"] == field_id]
    if not records:
        return None
    return max(records, key=lambda w: w["date"])


def generate_schedule(field_id: int, start: date | str | None = None,
                      days: int = 30) -> list[dict]:
    """Generate rule-based irrigation entries for a field.

    The first watering is ``interval`` days after the last recorded
    watering (or ``start`` when nothing was ever watered), then every
    ``interval`` days up to ``start + days``. Water volume is field
    size x the crop's litres-per-acre. Dates that already have a
    pending schedule are skipped. Returns the entries created.

    Raises :class:`IrrigationError` for a missing field or bad dates.
    """
    from datetime import timedelta
    field = get_field(field_id)
    if field is None:
        raise IrrigationError(f"No field with id {field_id}.")
    start_date = _to_date(start, "start date") or date.today()
    if days < 1:
        raise IrrigationError("Days ahead must be at least 1.")
    needs = WATER_NEEDS[field["crop"]]
    interval = int(needs["interval_days"])
    litres = round(float(field["size_acres"]) * needs["litres_per_acre"], 1)
    last = last_watering(field_id)
    if last is not None:
        first = parse_date(last["date"]) + timedelta(days=interval)
    else:
        first = start_date
    end = start_date + timedelta(days=days)
    existing = {(s["field_id"], s["date"]) for s in load_data()["schedules"]
                if s.get("status") == "pending"}
    created: list[dict] = []
    current = first
    while current <= end:
        if (field_id, current.isoformat()) not in existing:
            created.append(add_schedule(field_id=field_id, date=current,
                                        litres=litres, status="pending"))
        current += timedelta(days=interval)
    return created


def dashboard_stats() -> dict:
    """Return ``{"fields", "pending", "waterings", "total_litres", "next_due"}``."""
    data = load_data()
    pending = [s for s in data["schedules"] if s.get("status") == "pending"]
    total_litres = sum(float(w.get("litres") or 0) for w in data["waterings"])
    next_due = min((s["date"] for s in pending), default=None)
    return {
        "fields": len(data["fields"]),
        "pending": len(pending),
        "waterings": len(data["waterings"]),
        "total_litres": total_litres,
        "next_due": next_due,
    }



# ---------------------------------------------------------------------------
# Command-line wrappers (thin: arguments -> service -> printed output)
# ---------------------------------------------------------------------------

def cmd_add_field(args: argparse.Namespace) -> int:
    """Add a field from parsed CLI arguments."""
    try:
        record = add_field(name=args.name, crop=args.crop, size_acres=args.size_acres, soil_type=args.soil_type)
    except IrrigationError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Added Field [#{record['id']}] {record.get('name') or ''}")
    return 0


def cmd_list_fields(args: argparse.Namespace) -> int:
    """List fields from parsed CLI arguments."""
    records = list_fields()
    if not records:
        print("No fields found.")
        return 0
    for record in records:
        print(format_field(record))
    return 0


def cmd_delete_field(args: argparse.Namespace) -> int:
    """Delete a field from parsed CLI arguments."""
    try:
        record = delete_field(args.id)
    except IrrigationError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Deleted Field [#{record['id']}].")
    return 0


def cmd_edit_field(args: argparse.Namespace) -> int:
    """Edit a field from parsed CLI arguments."""
    try:
        record, changed = update_field(args.id, name=args.name, crop=args.crop, size_acres=args.size_acres, soil_type=args.soil_type)
    except IrrigationError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Updated Field [#{record['id']}]: {', '.join(changed)}.")
    return 0


def format_field(record: dict) -> str:
    """Render one field as a line for the command line."""
    return f"[{record['id']}] Field name: {record.get('name') or '-'} | Crop: {record.get('crop') or '-'} | Size (acres): {record.get('size_acres') or '-'} | Soil type: {record.get('soil_type') or '-'}"


def cmd_add_watering(args: argparse.Namespace) -> int:
    """Add a watering from parsed CLI arguments."""
    try:
        record = add_watering(field_id=args.field_id, date=args.date, litres=args.litres, method=args.method)
    except IrrigationError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Added Watering record [#{record['id']}] {record.get('date') or ''}")
    return 0


def cmd_list_waterings(args: argparse.Namespace) -> int:
    """List waterings from parsed CLI arguments."""
    records = list_waterings()
    if not records:
        print("No waterings found.")
        return 0
    for record in records:
        print(format_watering(record))
    return 0


def cmd_delete_watering(args: argparse.Namespace) -> int:
    """Delete a watering from parsed CLI arguments."""
    try:
        record = delete_watering(args.id)
    except IrrigationError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Deleted Watering record [#{record['id']}].")
    return 0


def cmd_edit_watering(args: argparse.Namespace) -> int:
    """Edit a watering from parsed CLI arguments."""
    try:
        record, changed = update_watering(args.id, field_id=args.field_id, date=args.date, litres=args.litres, method=args.method, clear_date=args.clear_date)
    except IrrigationError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Updated Watering record [#{record['id']}]: {', '.join(changed)}.")
    return 0


def format_watering(record: dict) -> str:
    """Render one watering as a line for the command line."""
    return f"[{record['id']}] Field: {record.get('field_id') or '-'} | Date: {record.get('date') or '-'} | Water (litres): {record.get('litres') or '-'} | Method: {record.get('method') or '-'}"


def cmd_add_schedule(args: argparse.Namespace) -> int:
    """Add a schedule from parsed CLI arguments."""
    try:
        record = add_schedule(field_id=args.field_id, date=args.date, litres=args.litres, status=args.status)
    except IrrigationError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Added Scheduled irrigation [#{record['id']}] {record.get('date') or ''}")
    return 0


def cmd_list_schedules(args: argparse.Namespace) -> int:
    """List schedules from parsed CLI arguments."""
    records = list_schedules()
    if not records:
        print("No schedules found.")
        return 0
    for record in records:
        print(format_schedule(record))
    return 0


def cmd_delete_schedule(args: argparse.Namespace) -> int:
    """Delete a schedule from parsed CLI arguments."""
    try:
        record = delete_schedule(args.id)
    except IrrigationError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Deleted Scheduled irrigation [#{record['id']}].")
    return 0


def cmd_edit_schedule(args: argparse.Namespace) -> int:
    """Edit a schedule from parsed CLI arguments."""
    try:
        record, changed = update_schedule(args.id, field_id=args.field_id, date=args.date, litres=args.litres, status=args.status, clear_date=args.clear_date)
    except IrrigationError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Updated Scheduled irrigation [#{record['id']}]: {', '.join(changed)}.")
    return 0


def format_schedule(record: dict) -> str:
    """Render one schedule as a line for the command line."""
    return f"[{record['id']}] Field: {record.get('field_id') or '-'} | Scheduled date: {record.get('date') or '-'} | Water (litres): {record.get('litres') or '-'} | Status: {record.get('status') or '-'}"



def cmd_generate(args: argparse.Namespace) -> int:
    """Generate an irrigation schedule from parsed CLI arguments."""
    try:
        created = generate_schedule(args.field_id, args.from_date, args.days)
    except IrrigationError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    if not created:
        print("No new irrigations needed in that window.")
        return 0
    for entry in created:
        print(f"Scheduled {entry['date']}: {entry['litres']} litres "
              f"for field #{entry['field_id']}.")
    return 0


def cmd_mark_done(args: argparse.Namespace) -> int:
    """Mark a scheduled irrigation as done."""
    try:
        record, _ = update_schedule(args.id, status="done")
    except IrrigationError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Marked scheduled irrigation [{record['id']}] on {record['date']} as done.")
    return 0



def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="irrigation_scheduler.py",
        description="Irrigation Scheduler — Create irrigation schedules based on crop type, field size, and recorded watering history.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add-field", help="Add a new field.")
    p_add.add_argument("--name", required=True, help="Field name.")
    p_add.add_argument("--crop", choices=['wheat', 'rice', 'cotton', 'maize', 'sugarcane', 'vegetables'], default='wheat', help="Crop.")
    p_add.add_argument("--size_acres", type=float, required=True, help="Size (acres).")
    p_add.add_argument("--soil_type", choices=['loamy', 'clay', 'sandy', 'silt'], default='loamy', help="Soil type.")
    p_add.set_defaults(func=cmd_add_field)

    p_list = sub.add_parser("list-fields", help="List fields.")
    p_list.set_defaults(func=cmd_list_fields)

    p_del = sub.add_parser("delete-field", help="Delete a field.")
    p_del.add_argument("id", type=int, help="Record id.")
    p_del.set_defaults(func=cmd_delete_field)

    p_edit = sub.add_parser("edit-field", help="Edit a field.")
    p_edit.add_argument("id", type=int, help="Record id.")
    p_edit.add_argument("--name", help="New field name.")
    p_edit.add_argument("--crop", choices=['wheat', 'rice', 'cotton', 'maize', 'sugarcane', 'vegetables'], help="New crop.")
    p_edit.add_argument("--size_acres", type=float, help="New size (acres).")
    p_edit.add_argument("--soil_type", choices=['loamy', 'clay', 'sandy', 'silt'], help="New soil type.")
    p_edit.set_defaults(func=cmd_edit_field)

    p_add = sub.add_parser("add-watering", help="Add a new watering record.")
    p_add.add_argument("--field_id", type=int, required=True, help="Field (id).")
    p_add.add_argument("--date", type=parse_date, required=True, help="Date (YYYY-MM-DD).")
    p_add.add_argument("--litres", type=float, required=True, help="Water (litres).")
    p_add.add_argument("--method", choices=['flood', 'drip', 'sprinkler', 'rain'], default='flood', help="Method.")
    p_add.set_defaults(func=cmd_add_watering)

    p_list = sub.add_parser("list-waterings", help="List waterings.")
    p_list.set_defaults(func=cmd_list_waterings)

    p_del = sub.add_parser("delete-watering", help="Delete a watering record.")
    p_del.add_argument("id", type=int, help="Record id.")
    p_del.set_defaults(func=cmd_delete_watering)

    p_edit = sub.add_parser("edit-watering", help="Edit a watering record.")
    p_edit.add_argument("id", type=int, help="Record id.")
    p_edit.add_argument("--field_id", type=int, help="New field (id).")
    p_edit.add_argument("--date", type=parse_date, help="New date (YYYY-MM-DD).")
    p_edit.add_argument("--clear-date", action="store_true", help="Remove the date.")
    p_edit.add_argument("--litres", type=float, help="New water (litres).")
    p_edit.add_argument("--method", choices=['flood', 'drip', 'sprinkler', 'rain'], help="New method.")
    p_edit.set_defaults(func=cmd_edit_watering)

    p_add = sub.add_parser("add-schedule", help="Add a new scheduled irrigation.")
    p_add.add_argument("--field_id", type=int, required=True, help="Field (id).")
    p_add.add_argument("--date", type=parse_date, required=True, help="Scheduled date (YYYY-MM-DD).")
    p_add.add_argument("--litres", type=float, required=True, help="Water (litres).")
    p_add.add_argument("--status", choices=['pending', 'done', 'skipped'], default='pending', help="Status.")
    p_add.set_defaults(func=cmd_add_schedule)

    p_list = sub.add_parser("list-schedules", help="List schedules.")
    p_list.set_defaults(func=cmd_list_schedules)

    p_del = sub.add_parser("delete-schedule", help="Delete a scheduled irrigation.")
    p_del.add_argument("id", type=int, help="Record id.")
    p_del.set_defaults(func=cmd_delete_schedule)

    p_edit = sub.add_parser("edit-schedule", help="Edit a scheduled irrigation.")
    p_edit.add_argument("id", type=int, help="Record id.")
    p_edit.add_argument("--field_id", type=int, help="New field (id).")
    p_edit.add_argument("--date", type=parse_date, help="New scheduled date (YYYY-MM-DD).")
    p_edit.add_argument("--clear-date", action="store_true", help="Remove the scheduled date.")
    p_edit.add_argument("--litres", type=float, help="New water (litres).")
    p_edit.add_argument("--status", choices=['pending', 'done', 'skipped'], help="New status.")
    p_edit.set_defaults(func=cmd_edit_schedule)


    p_gen = sub.add_parser("generate", help="Generate an irrigation schedule for a field.")
    p_gen.add_argument("field_id", type=int, help="Field id.")
    p_gen.add_argument("--days", type=int, default=30, help="Days ahead to schedule (default: 30).")
    p_gen.add_argument("--from-date", type=parse_date, default=None, dest="from_date",
                       help="Start date as YYYY-MM-DD (default: today).")
    p_gen.set_defaults(func=cmd_generate)

    p_done = sub.add_parser("mark-done", help="Mark a scheduled irrigation as done.")
    p_done.add_argument("id", type=int, help="Schedule id.")
    p_done.set_defaults(func=cmd_mark_done)


    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point for the command-line app."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
