"""
Tests for the REST API.

Uses FastAPI's test client to send HTTP requests
without starting a real server.
"""

import pytest
from fastapi.testclient import TestClient

from ais_simulator.core.simulation import Simulation
from ais_simulator.core.alerts import AlertSystem
from ais_simulator.core.scenario import ScenarioLoader
from ais_simulator.core.vessel import (
    Vessel, SHIP_TYPE_CARGO,
    NAV_UNDERWAY_ENGINE, VESSEL_CLASS_A
)
from ais_simulator.transport.manager import TransportManager
from ais_simulator.api.rest_api import create_api


# ── Test fixtures ─────────────────────────────────────────────────

def make_test_vessel(mmsi=235000001, name="TEST VESSEL"):
    return Vessel(
        mmsi         = mmsi,
        vessel_name  = name,
        call_sign    = "TEST01",
        vessel_class = VESSEL_CLASS_A,
        ship_type    = SHIP_TYPE_CARGO,
        lat          = 51.5074,
        lon          = -0.1278,
        sog          = 10.0,
        cog          = 90.0,
        heading      = 90,
        nav_status   = NAV_UNDERWAY_ENGINE,
        channel      = "A"
    )


def make_test_client():
    """Create a test client with a minimal simulator setup."""
    sim     = Simulation()
    alerts  = AlertSystem()
    manager = TransportManager()
    loader  = ScenarioLoader()

    sim.add_vessel(make_test_vessel(235000001, "EVER GIVEN"))
    sim.add_vessel(make_test_vessel(244000001, "ROTTERDAM STAR"))
    sim._running = True

    app    = create_api(sim, alerts, manager, loader)
    client = TestClient(app)
    return client, sim, alerts


# ── Root endpoint tests ───────────────────────────────────────────

def test_root_returns_200():
    client, _, _ = make_test_client()
    response = client.get("/")
    assert response.status_code == 200


def test_root_has_name():
    client, _, _ = make_test_client()
    data = client.get("/").json()
    assert "name" in data
    assert "AIS Simulator" in data["name"]


# ── Status endpoint tests ─────────────────────────────────────────

def test_status_returns_200():
    client, _, _ = make_test_client()
    response = client.get("/status")
    assert response.status_code == 200


def test_status_has_required_fields():
    client, _, _ = make_test_client()
    data = client.get("/status").json()
    assert "status" in data
    assert "vessel_count" in data
    assert "uptime_seconds" in data
    assert "sentences_sent" in data
    assert "active_alerts" in data


def test_status_vessel_count():
    client, _, _ = make_test_client()
    data = client.get("/status").json()
    assert data["vessel_count"] == 2


def test_status_running():
    client, _, _ = make_test_client()
    data = client.get("/status").json()
    assert data["status"] == "running"


# ── Vessels endpoint tests ────────────────────────────────────────

def test_vessels_returns_200():
    client, _, _ = make_test_client()
    response = client.get("/vessels")
    assert response.status_code == 200


def test_vessels_count():
    client, _, _ = make_test_client()
    data = client.get("/vessels").json()
    assert data["count"] == 2


def test_vessels_has_correct_mmsi():
    client, _, _ = make_test_client()
    data = client.get("/vessels").json()
    mmsis = [v["mmsi"] for v in data["vessels"]]
    assert 235000001 in mmsis
    assert 244000001 in mmsis


def test_vessels_has_position_fields():
    client, _, _ = make_test_client()
    data = client.get("/vessels").json()
    vessel = data["vessels"][0]
    assert "lat" in vessel
    assert "lon" in vessel
    assert "sog" in vessel
    assert "cog" in vessel


# ── Single vessel endpoint tests ──────────────────────────────────

def test_get_vessel_by_mmsi():
    client, _, _ = make_test_client()
    response = client.get("/vessels/235000001")
    assert response.status_code == 200
    data = response.json()
    assert data["mmsi"] == 235000001


def test_get_vessel_not_found():
    client, _, _ = make_test_client()
    response = client.get("/vessels/999999999")
    assert response.status_code == 404


# ── Alerts endpoint tests ─────────────────────────────────────────

def test_alerts_returns_200():
    client, _, _ = make_test_client()
    response = client.get("/alerts")
    assert response.status_code == 200


def test_alerts_has_count():
    client, _, _ = make_test_client()
    data = client.get("/alerts").json()
    assert "count" in data
    assert "alerts" in data


def test_alerts_empty_when_no_danger():
    client, _, _ = make_test_client()
    data = client.get("/alerts").json()
    assert data["count"] == 0


# ── Simulation control tests ──────────────────────────────────────

def test_pause_simulation():
    client, sim, _ = make_test_client()
    response = client.post("/simulation/pause")
    assert response.status_code == 200
    assert sim._paused is True


def test_resume_simulation():
    client, sim, _ = make_test_client()
    sim._paused = True
    response = client.post("/simulation/resume")
    assert response.status_code == 200
    assert sim._paused is False


def test_reset_simulation():
    client, sim, _ = make_test_client()
    sim._tick_count = 1000
    response = client.post("/simulation/reset")
    assert response.status_code == 200
    assert sim._tick_count == 0


# ── Scenario load tests ───────────────────────────────────────────

def test_load_valid_scenario():
    client, sim, _ = make_test_client()
    response = client.post("/scenario/load", json={
        "file": "scenarios\\thames_collision.json"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True


def test_load_invalid_scenario():
    client, _, _ = make_test_client()
    response = client.post("/scenario/load", json={
        "file": "scenarios\\does_not_exist.json"
    })
    assert response.status_code == 400


# ── Dashboard test ────────────────────────────────────────────────

def test_dashboard_returns_html():
    client, _, _ = make_test_client()
    response = client.get("/dashboard")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "VTS" in response.text or "AIS" in response.text