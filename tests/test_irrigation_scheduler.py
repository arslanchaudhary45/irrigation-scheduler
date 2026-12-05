"""Irrigation Scheduler — unit tests for the service layer (irrigation_scheduler.py).

Run from the project folder with:

    pip install -r requirements-dev.txt
    pytest

Tests use a temporary data file (``irrigation_scheduler.DATA_FILE`` is pointed at
``tmp_path``), so they never touch the real data file.
"""

from __future__ import annotations

import json

import pytest

import irrigation_scheduler


@pytest.fixture(autouse=True)
def isolated_data_file(tmp_path, monkeypatch):
    """Point the service at a fresh temporary data file per test."""
    monkeypatch.setattr(irrigation_scheduler, "DATA_FILE", str(tmp_path / "irrigation.json"))


def test_add_field_happy_path():
    """Adding a field stores it with an id."""
    record = irrigation_scheduler.add_field(name="North Field", crop="wheat", size_acres=4.0, soil_type="loamy")
    assert record["id"] == 1
    assert len(irrigation_scheduler.list_fields()) == 1


def test_add_field_rejects_bad_input():
    """Invalid field input is refused with a clear error."""
    with pytest.raises(irrigation_scheduler.IrrigationError):
        irrigation_scheduler.add_field(name="", crop="wheat", size_acres=4.0, soil_type="loamy")


def test_delete_field_removes_and_missing_raises():
    """Deleting removes the field; a missing id is an error."""
    irrigation_scheduler.add_field(name="North Field", crop="wheat", size_acres=4.0, soil_type="loamy")
    deleted = irrigation_scheduler.delete_field(1)
    assert deleted["id"] == 1
    assert irrigation_scheduler.list_fields() == []
    with pytest.raises(irrigation_scheduler.IrrigationError, match="No field with id 9"):
        irrigation_scheduler.delete_field(9)


def test_update_field_changes_fields():
    """Updating changes the given fields and reports them."""
    irrigation_scheduler.add_field(name="North Field", crop="wheat", size_acres=4.0, soil_type="loamy")
    record, changed = irrigation_scheduler.update_field(1, size_acres=5.0)
    assert changed
    assert irrigation_scheduler.get_field(1)['id'] == 1


def test_update_field_nothing_to_change_raises():
    """Updating with no fields is an error, not a silent no-op."""
    irrigation_scheduler.add_field(name="North Field", crop="wheat", size_acres=4.0, soil_type="loamy")
    with pytest.raises(irrigation_scheduler.IrrigationError, match="Nothing to change"):
        irrigation_scheduler.update_field(1)


def test_get_field_missing_returns_none():
    """Looking up a missing field returns None."""
    assert irrigation_scheduler.get_field(99) is None


def test_add_watering_happy_path():
    """Adding a watering stores it with an id."""
    irrigation_scheduler.add_field(name="North Field", crop="wheat", size_acres=4.0, soil_type="loamy")
    record = irrigation_scheduler.add_watering(field_id=1, date="2026-11-20", litres=100000.0, method="flood")
    assert record["id"] == 1
    assert len(irrigation_scheduler.list_waterings()) == 1


def test_add_watering_rejects_bad_input():
    """Invalid watering input is refused with a clear error."""
    with pytest.raises(irrigation_scheduler.IrrigationError):
        irrigation_scheduler.add_watering(field_id=1, date="2026-11-20", litres=-1.0, method="flood")


def test_delete_watering_removes_and_missing_raises():
    """Deleting removes the watering; a missing id is an error."""
    irrigation_scheduler.add_field(name="North Field", crop="wheat", size_acres=4.0, soil_type="loamy")
    irrigation_scheduler.add_watering(field_id=1, date="2026-11-20", litres=100000.0, method="flood")
    deleted = irrigation_scheduler.delete_watering(1)
    assert deleted["id"] == 1
    assert irrigation_scheduler.list_waterings() == []
    with pytest.raises(irrigation_scheduler.IrrigationError, match="No watering with id 9"):
        irrigation_scheduler.delete_watering(9)


def test_update_watering_changes_fields():
    """Updating changes the given fields and reports them."""
    irrigation_scheduler.add_field(name="North Field", crop="wheat", size_acres=4.0, soil_type="loamy")
    irrigation_scheduler.add_watering(field_id=1, date="2026-11-20", litres=100000.0, method="flood")
    record, changed = irrigation_scheduler.update_watering(1, method="drip")
    assert changed
    assert irrigation_scheduler.get_watering(1)['id'] == 1


def test_update_watering_nothing_to_change_raises():
    """Updating with no fields is an error, not a silent no-op."""
    irrigation_scheduler.add_field(name="North Field", crop="wheat", size_acres=4.0, soil_type="loamy")
    irrigation_scheduler.add_watering(field_id=1, date="2026-11-20", litres=100000.0, method="flood")
    with pytest.raises(irrigation_scheduler.IrrigationError, match="Nothing to change"):
        irrigation_scheduler.update_watering(1)


def test_get_watering_missing_returns_none():
    """Looking up a missing watering returns None."""
    assert irrigation_scheduler.get_watering(99) is None


def test_add_schedule_happy_path():
    """Adding a schedule stores it with an id."""
    irrigation_scheduler.add_field(name="North Field", crop="wheat", size_acres=4.0, soil_type="loamy")
    record = irrigation_scheduler.add_schedule(field_id=1, date="2026-12-04", litres=100000.0, status="pending")
    assert record["id"] == 1
    assert len(irrigation_scheduler.list_schedules()) == 1


def test_add_schedule_rejects_bad_input():
    """Invalid schedule input is refused with a clear error."""
    with pytest.raises(irrigation_scheduler.IrrigationError):
        irrigation_scheduler.add_schedule(field_id=99, date="2026-12-04", litres=100000.0, status="pending")


def test_delete_schedule_removes_and_missing_raises():
    """Deleting removes the schedule; a missing id is an error."""
    irrigation_scheduler.add_field(name="North Field", crop="wheat", size_acres=4.0, soil_type="loamy")
    irrigation_scheduler.add_schedule(field_id=1, date="2026-12-04", litres=100000.0, status="pending")
    deleted = irrigation_scheduler.delete_schedule(1)
    assert deleted["id"] == 1
    assert irrigation_scheduler.list_schedules() == []
    with pytest.raises(irrigation_scheduler.IrrigationError, match="No schedule with id 9"):
        irrigation_scheduler.delete_schedule(9)


def test_update_schedule_changes_fields():
    """Updating changes the given fields and reports them."""
    irrigation_scheduler.add_field(name="North Field", crop="wheat", size_acres=4.0, soil_type="loamy")
    irrigation_scheduler.add_schedule(field_id=1, date="2026-12-04", litres=100000.0, status="pending")
    record, changed = irrigation_scheduler.update_schedule(1, status="done")
    assert changed
    assert irrigation_scheduler.get_schedule(1)['id'] == 1


def test_update_schedule_nothing_to_change_raises():
    """Updating with no fields is an error, not a silent no-op."""
    irrigation_scheduler.add_field(name="North Field", crop="wheat", size_acres=4.0, soil_type="loamy")
    irrigation_scheduler.add_schedule(field_id=1, date="2026-12-04", litres=100000.0, status="pending")
    with pytest.raises(irrigation_scheduler.IrrigationError, match="Nothing to change"):
        irrigation_scheduler.update_schedule(1)


def test_get_schedule_missing_returns_none():
    """Looking up a missing schedule returns None."""
    assert irrigation_scheduler.get_schedule(99) is None



def test_generate_schedule_uses_last_watering_and_interval():
    """First watering is one wheat interval after the last watering."""
    irrigation_scheduler.add_field(name="North", crop="wheat", size_acres=4.0, soil_type="loamy")
    irrigation_scheduler.add_watering(field_id=1, date="2026-11-20", litres=100000.0, method="flood")
    created = irrigation_scheduler.generate_schedule(1, start="2026-11-27", days=30)
    assert created
    assert created[0]["date"] == "2026-12-04"  # 14 days after 20 Nov
    assert created[0]["litres"] == 100000.0  # 4 acres x 25000 L/acre
    assert created[1]["date"] == "2026-12-18"


def test_generate_schedule_skips_existing_pending():
    """Running generate twice does not duplicate pending entries."""
    irrigation_scheduler.add_field(name="North", crop="wheat", size_acres=4.0, soil_type="loamy")
    first = irrigation_scheduler.generate_schedule(1, start="2026-11-27", days=30)
    second = irrigation_scheduler.generate_schedule(1, start="2026-11-27", days=30)
    assert second == []
    assert len(irrigation_scheduler.list_schedules()) == len(first)


def test_generate_schedule_missing_field_raises():
    """Generating for a missing field is an error."""
    with pytest.raises(irrigation_scheduler.IrrigationError, match="No field with id 9"):
        irrigation_scheduler.generate_schedule(9)



def test_load_data_survives_corrupted_file(tmp_path, monkeypatch):
    """A corrupted data file starts empty instead of crashing."""
    bad_file = tmp_path / "irrigation.json"
    bad_file.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(irrigation_scheduler, "DATA_FILE", str(bad_file))
    assert irrigation_scheduler.load_data() == {} or all(v == [] for v in irrigation_scheduler.load_data().values())


def test_save_and_load_round_trip():
    """Saved records load back exactly."""
    irrigation_scheduler.add_field(name="North Field", crop="wheat", size_acres=4.0, soil_type="loamy")
    stored = json.loads(open(irrigation_scheduler.DATA_FILE, encoding='utf-8').read())
    assert len(stored['fields']) == 1
    assert irrigation_scheduler.load_data()['fields'][0]['id'] == 1
