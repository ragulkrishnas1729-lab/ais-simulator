"""
Tests for ScenarioLoader.

Verifies that the loader correctly handles:
- Valid scenario files
- Missing files
- Invalid JSON
- Missing required fields
- Out of range values
- Duplicate MMSIs
"""

import json
import os
import pytest
from ais_simulator.core.scenario import ScenarioLoader, ScenarioError
from ais_simulator.core.vessel import (
    VESSEL_CLASS_A, VESSEL_CLASS_B,
    VESSEL_CLASS_BASE, VESSEL_CLASS_ATON
)


# ── Helpers ───────────────────────────────────────────────────────

def write_scenario(tmp_path, data: dict) -> str:
    """Write a scenario dict to a temp JSON file."""
    filepath = str(tmp_path / "test_scenario.json")
    with open(filepath, 'w') as f:
        json.dump(data, f)
    return filepath


def minimal_vessel(**overrides) -> dict:
    """Return a minimal valid vessel definition."""
    v = {
        "mmsi": 235000001,
        "vessel_name": "TEST VESSEL",
        "call_sign": "TEST01",
        "lat": 51.5,
        "lon": -0.1,
        "sog": 10.0,
        "cog": 90.0
    }
    v.update(overrides)
    return v


def minimal_scenario(**overrides) -> dict:
    """Return a minimal valid scenario."""
    s = {
        "scenario": {"name": "Test"},
        "vessels": [minimal_vessel()],
        "base_stations": [],
        "atons": []
    }
    s.update(overrides)
    return s


# ── Valid scenario tests ──────────────────────────────────────────

def test_load_valid_scenario(tmp_path):
    """Valid scenario loads without error."""
    filepath = write_scenario(tmp_path, minimal_scenario())
    loader = ScenarioLoader()
    vessels = loader.load(filepath)
    assert len(vessels) == 1
    assert vessels[0].mmsi == 235000001


def test_load_real_scenario_thames():
    """Real Thames scenario file loads correctly."""
    loader = ScenarioLoader()
    vessels = loader.load("scenarios\\thames_collision.json")
    assert len(vessels) > 0


def test_load_real_scenario_singapore():
    """Real Singapore scenario file loads correctly."""
    loader = ScenarioLoader()
    vessels = loader.load("scenarios\\singapore_traffic.json")
    assert len(vessels) > 0


def test_load_real_scenario_sar():
    """Real SAR scenario file loads correctly."""
    loader = ScenarioLoader()
    vessels = loader.load("scenarios\\sar_exercise.json")
    assert len(vessels) > 0


def test_vessel_class_a(tmp_path):
    """Class A vessel gets correct class."""
    v = minimal_vessel(vessel_class="A")
    filepath = write_scenario(tmp_path, minimal_scenario(vessels=[v]))
    vessels = ScenarioLoader().load(filepath)
    assert vessels[0].vessel_class == VESSEL_CLASS_A


def test_vessel_class_b(tmp_path):
    """Class B vessel gets correct class."""
    v = minimal_vessel(vessel_class="B", mmsi=338000001)
    filepath = write_scenario(tmp_path, minimal_scenario(vessels=[v]))
    vessels = ScenarioLoader().load(filepath)
    assert vessels[0].vessel_class == VESSEL_CLASS_B


def test_waypoints_loaded(tmp_path):
    """Waypoints are loaded correctly."""
    v = minimal_vessel(waypoints=[[51.5, -0.1], [51.4, -0.5]])
    filepath = write_scenario(tmp_path, minimal_scenario(vessels=[v]))
    vessels = ScenarioLoader().load(filepath)
    assert len(vessels[0].waypoints) == 2
    assert vessels[0].waypoints[0] == (51.5, -0.1)


def test_base_station_loaded(tmp_path):
    """Base station loads with correct class."""
    b = {
        "mmsi": 992310001,
        "vessel_name": "TEST BASE",
        "lat": 51.5,
        "lon": 0.0
    }
    s = minimal_scenario(base_stations=[b])
    filepath = write_scenario(tmp_path, s)
    vessels = ScenarioLoader().load(filepath)
    base = [v for v in vessels if v.vessel_class == VESSEL_CLASS_BASE]
    assert len(base) == 1
    assert base[0].mmsi == 992310001

def test_aton_loaded(tmp_path):
    """AtoN loads with correct class."""
    a = {
        "mmsi": 992320001,
        "vessel_name": "TEST LIGHT",
        "lat": 51.3,
        "lon": 1.4,
        "aton_type": 20
    }
    s = minimal_scenario(atons=[a])
    filepath = write_scenario(tmp_path, s)
    vessels = ScenarioLoader().load(filepath)
    atons = [v for v in vessels if v.vessel_class == VESSEL_CLASS_ATON]
    assert len(atons) == 1


# ── Error handling tests ──────────────────────────────────────────

def test_file_not_found():
    """Missing file raises ScenarioError."""
    loader = ScenarioLoader()
    with pytest.raises(ScenarioError, match="not found"):
        loader.load("nonexistent_file.json")


def test_invalid_json(tmp_path):
    """Invalid JSON raises ScenarioError."""
    filepath = str(tmp_path / "bad.json")
    with open(filepath, 'w') as f:
        f.write("{invalid json content")
    with pytest.raises(ScenarioError, match="Invalid JSON"):
        ScenarioLoader().load(filepath)


def test_missing_mmsi(tmp_path):
    """Vessel missing MMSI raises ScenarioError."""
    v = minimal_vessel()
    del v["mmsi"]
    filepath = write_scenario(tmp_path, minimal_scenario(vessels=[v]))
    with pytest.raises(ScenarioError, match="mmsi"):
        ScenarioLoader().load(filepath)


def test_missing_lat(tmp_path):
    """Vessel missing lat raises ScenarioError."""
    v = minimal_vessel()
    del v["lat"]
    filepath = write_scenario(tmp_path, minimal_scenario(vessels=[v]))
    with pytest.raises(ScenarioError, match="lat"):
        ScenarioLoader().load(filepath)


def test_invalid_mmsi_8_digits(tmp_path):
    """8-digit MMSI raises ScenarioError."""
    v = minimal_vessel(mmsi=12345678)
    filepath = write_scenario(tmp_path, minimal_scenario(vessels=[v]))
    with pytest.raises(ScenarioError, match="MMSI"):
        ScenarioLoader().load(filepath)


def test_invalid_latitude(tmp_path):
    """Latitude > 90 raises ScenarioError."""
    v = minimal_vessel(lat=91.0)
    filepath = write_scenario(tmp_path, minimal_scenario(vessels=[v]))
    with pytest.raises(ScenarioError, match="latitude"):
        ScenarioLoader().load(filepath)


def test_invalid_longitude(tmp_path):
    """Longitude > 180 raises ScenarioError."""
    v = minimal_vessel(lon=181.0)
    filepath = write_scenario(tmp_path, minimal_scenario(vessels=[v]))
    with pytest.raises(ScenarioError, match="longitude"):
        ScenarioLoader().load(filepath)


def test_invalid_sog(tmp_path):
    """SOG > 102.2 raises ScenarioError."""
    v = minimal_vessel(sog=150.0)
    filepath = write_scenario(tmp_path, minimal_scenario(vessels=[v]))
    with pytest.raises(ScenarioError, match="SOG"):
        ScenarioLoader().load(filepath)


def test_duplicate_mmsi(tmp_path):
    """Two vessels with same MMSI raises ScenarioError."""
    v1 = minimal_vessel(mmsi=235000001)
    v2 = minimal_vessel(mmsi=235000001)
    filepath = write_scenario(tmp_path, minimal_scenario(
        vessels=[v1, v2]
    ))
    with pytest.raises(ScenarioError, match="already used"):
        ScenarioLoader().load(filepath)


def test_empty_scenario(tmp_path):
    """Scenario with no vessels raises ScenarioError."""
    s = {
        "scenario": {"name": "Empty"},
        "vessels": [],
        "base_stations": [],
        "atons": []
    }
    filepath = write_scenario(tmp_path, s)
    with pytest.raises(ScenarioError, match="no vessels"):
        ScenarioLoader().load(filepath)


def test_vessel_name_too_long(tmp_path):
    """Vessel name > 20 chars raises ScenarioError."""
    v = minimal_vessel(vessel_name="A" * 21)
    filepath = write_scenario(tmp_path, minimal_scenario(vessels=[v]))
    with pytest.raises(ScenarioError, match="vessel_name"):
        ScenarioLoader().load(filepath)