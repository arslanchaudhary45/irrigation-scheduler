#!/usr/bin/env python3
"""Irrigation Scheduler — web UI (Flask).

Thin routes only: each handler parses and validates its HTTP input,
calls one service function from :mod:`irrigation_scheduler`, then renders a page or
redirects. All rules (validation, ids, sorting, statuses) live in
``irrigation_scheduler.py``; nothing about records is decided here.

Run it with:

    pip install -r requirements.txt
    python app.py

Then open http://127.0.0.1:5000 in your browser.
Set the PORT environment variable to use a different port.
The command-line app still works exactly as before: python3 irrigation_scheduler.py --help
"""

import os
import sys
from datetime import date

from flask import Flask, flash, redirect, render_template, request, url_for

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import irrigation_scheduler as service

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-key")

APP_NAME = "Irrigation Scheduler"
APP_TAGLINE = "Rule-based watering schedules per crop and field"


def parse_date_field(value: str | None) -> date | None:
    """Parse a ``YYYY-MM-DD`` form value; ``None`` when blank.

    Raises :class:`service.IrrigationError` on a malformed date.
    """
    value = (value or "").strip()
    if not value:
        return None
    return service.parse_date(value)


def parse_number_field(value: str | None, label: str, kind: str = "float") -> float | int | None:
    """Parse a numeric form value; ``None`` when blank."""
    value = (value or "").strip()
    if not value:
        return None
    try:
        return float(value) if kind == "float" else int(value)
    except ValueError:
        raise service.IrrigationError(f"{label} must be a number, got {value!r}.")


@app.context_processor
def inject_globals() -> dict:
    """Make the app name and tagline available to every template."""
    return {"app_name": APP_NAME, "app_tagline": APP_TAGLINE}


@app.route("/")
def index() -> str:
    """Dashboard: stat cards, forms and tables for every record type."""
    fields = service.list_fields()
    waterings = service.list_waterings()
    schedules = service.list_schedules()
    try:
        stats = service.dashboard_stats()
    except service.IrrigationError as exc:
        flash(str(exc), "error")
        stats = {}
    fields_names = {r['id']: r.get('name') or str(r['id']) for r in fields}
    fields_names = {r['id']: r.get('name') or str(r['id']) for r in fields}
    return render_template("index.html", stats=stats, fields=fields, waterings=waterings, schedules=schedules, fields_names=fields_names)


@app.route("/add-field", methods=["POST"])
def add_field() -> str:
    """Add a field from the dashboard form, then go back."""
    try:
        name = request.form.get("name", "")
        crop = request.form.get("crop", "")
        size_acres = parse_number_field(request.form.get("size_acres"), "Size (acres)", "float")
        soil_type = request.form.get("soil_type", "")
        record = service.add_field(name=name, crop=crop, size_acres=size_acres, soil_type=soil_type)
    except service.IrrigationError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Added field [#{record['id']}].", "success")
    return redirect(url_for("index"))


@app.route("/delete-field/<int:record_id>", methods=["POST"])
def delete_field(record_id: int) -> str:
    """Delete a field, then go back to the list."""
    try:
        record = service.delete_field(record_id)
    except service.IrrigationError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Deleted field [#{record['id']}].", "success")
    return redirect(url_for("index"))


@app.route("/edit-field/<int:record_id>")
def edit_field_form(record_id: int) -> str:
    """Show the edit form for one field."""
    record = service.get_field(record_id)
    if record is None:
        flash(f"No field with id {record_id}.", "error")
        return redirect(url_for("index"))
    return render_template("edit_field.html", record=record)


@app.route("/edit-field/<int:record_id>", methods=["POST"])
def edit_field(record_id: int) -> str:
    """Save an edited field, then go back to the list."""
    current = service.get_field(record_id)
    if current is None:
        flash(f"No field with id {record_id}.", "error")
        return redirect(url_for("index"))
    try:
        name = request.form.get("name", "")
        crop = request.form.get("crop", "")
        size_acres = parse_number_field(request.form.get("size_acres"), "Size (acres)", "float")
        soil_type = request.form.get("soil_type", "")
        record, changed = service.update_field(record_id, name=name.strip() if name.strip() != (current.get("name") or '') else None, crop=crop if crop != current.get("crop") else None, size_acres=size_acres if size_acres != current.get("size_acres") else None, soil_type=soil_type if soil_type != current.get("soil_type") else None)
    except service.IrrigationError as exc:
        flash(str(exc), "error")
        return redirect(url_for("edit_field_form", record_id=record_id))
    flash(f"Updated field [#{record['id']}]: {', '.join(changed)}.", "success")
    return redirect(url_for("index"))


@app.route("/add-watering", methods=["POST"])
def add_watering() -> str:
    """Add a watering record from the dashboard form, then go back."""
    try:
        field_id = parse_number_field(request.form.get("field_id"), "Field", "int")
        date = parse_date_field(request.form.get("date"))
        litres = parse_number_field(request.form.get("litres"), "Water (litres)", "float")
        method = request.form.get("method", "")
        record = service.add_watering(field_id=field_id, date=date, litres=litres, method=method)
    except service.IrrigationError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Added watering record [#{record['id']}].", "success")
    return redirect(url_for("index"))


@app.route("/delete-watering/<int:record_id>", methods=["POST"])
def delete_watering(record_id: int) -> str:
    """Delete a watering record, then go back to the list."""
    try:
        record = service.delete_watering(record_id)
    except service.IrrigationError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Deleted watering record [#{record['id']}].", "success")
    return redirect(url_for("index"))


@app.route("/edit-watering/<int:record_id>")
def edit_watering_form(record_id: int) -> str:
    """Show the edit form for one watering record."""
    record = service.get_watering(record_id)
    if record is None:
        flash(f"No watering with id {record_id}.", "error")
        return redirect(url_for("index"))
    return render_template("edit_watering.html", record=record, fields=service.list_fields())


@app.route("/edit-watering/<int:record_id>", methods=["POST"])
def edit_watering(record_id: int) -> str:
    """Save an edited watering record, then go back to the list."""
    current = service.get_watering(record_id)
    if current is None:
        flash(f"No watering with id {record_id}.", "error")
        return redirect(url_for("index"))
    try:
        field_id = parse_number_field(request.form.get("field_id"), "Field", "int")
        date = parse_date_field(request.form.get("date"))
        litres = parse_number_field(request.form.get("litres"), "Water (litres)", "float")
        method = request.form.get("method", "")
        record, changed = service.update_watering(record_id, field_id=field_id if field_id != current.get("field_id") else None, date=date, clear_date=(date is None and bool(current.get("date"))), litres=litres if litres != current.get("litres") else None, method=method if method != current.get("method") else None)
    except service.IrrigationError as exc:
        flash(str(exc), "error")
        return redirect(url_for("edit_watering_form", record_id=record_id))
    flash(f"Updated watering record [#{record['id']}]: {', '.join(changed)}.", "success")
    return redirect(url_for("index"))


@app.route("/add-schedule", methods=["POST"])
def add_schedule() -> str:
    """Add a scheduled irrigation from the dashboard form, then go back."""
    try:
        field_id = parse_number_field(request.form.get("field_id"), "Field", "int")
        date = parse_date_field(request.form.get("date"))
        litres = parse_number_field(request.form.get("litres"), "Water (litres)", "float")
        status = request.form.get("status", "")
        record = service.add_schedule(field_id=field_id, date=date, litres=litres, status=status)
    except service.IrrigationError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Added scheduled irrigation [#{record['id']}].", "success")
    return redirect(url_for("index"))


@app.route("/delete-schedule/<int:record_id>", methods=["POST"])
def delete_schedule(record_id: int) -> str:
    """Delete a scheduled irrigation, then go back to the list."""
    try:
        record = service.delete_schedule(record_id)
    except service.IrrigationError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Deleted scheduled irrigation [#{record['id']}].", "success")
    return redirect(url_for("index"))


@app.route("/edit-schedule/<int:record_id>")
def edit_schedule_form(record_id: int) -> str:
    """Show the edit form for one scheduled irrigation."""
    record = service.get_schedule(record_id)
    if record is None:
        flash(f"No schedule with id {record_id}.", "error")
        return redirect(url_for("index"))
    return render_template("edit_schedule.html", record=record, fields=service.list_fields())


@app.route("/edit-schedule/<int:record_id>", methods=["POST"])
def edit_schedule(record_id: int) -> str:
    """Save an edited scheduled irrigation, then go back to the list."""
    current = service.get_schedule(record_id)
    if current is None:
        flash(f"No schedule with id {record_id}.", "error")
        return redirect(url_for("index"))
    try:
        field_id = parse_number_field(request.form.get("field_id"), "Field", "int")
        date = parse_date_field(request.form.get("date"))
        litres = parse_number_field(request.form.get("litres"), "Water (litres)", "float")
        status = request.form.get("status", "")
        record, changed = service.update_schedule(record_id, field_id=field_id if field_id != current.get("field_id") else None, date=date, clear_date=(date is None and bool(current.get("date"))), litres=litres if litres != current.get("litres") else None, status=status if status != current.get("status") else None)
    except service.IrrigationError as exc:
        flash(str(exc), "error")
        return redirect(url_for("edit_schedule_form", record_id=record_id))
    flash(f"Updated scheduled irrigation [#{record['id']}]: {', '.join(changed)}.", "success")
    return redirect(url_for("index"))



@app.route("/generate", methods=["POST"])
def generate() -> str:
    """Generate a schedule from the dashboard form, then go back."""
    try:
        field_id = parse_number_field(request.form.get("field_id"), "Field", "int")
        if field_id is None:
            raise service.IrrigationError("Field is required.")
        days_raw = parse_number_field(request.form.get("days"), "Days", "int")
        days = int(days_raw) if days_raw is not None else 30
        created = service.generate_schedule(int(field_id), date.today(), days)
    except service.IrrigationError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    if created:
        flash(f"Generated {len(created)} irrigation(s).", "success")
    else:
        flash("No new irrigations needed in that window.", "success")
    return redirect(url_for("index"))


@app.route("/schedule-done/<int:record_id>", methods=["POST"])
def mark_schedule_done(record_id: int) -> str:
    """Mark a scheduled irrigation done, then go back to the list."""
    try:
        service.update_schedule(record_id, status="done")
    except service.IrrigationError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Marked scheduled irrigation [{record_id}] as done.", "success")
    return redirect(url_for("index"))



if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port)
