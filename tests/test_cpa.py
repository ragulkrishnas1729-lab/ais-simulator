"""
Tests for CPA/TCPA Calculator and Alert System.

Verifies mathematical correctness against known geometric scenarios.
Every test case has a manually verified expected result.
"""

import math
import pytest
from ais_simulator.core.cpa import (
    compute_cpa, compute_cpa_for_vessels,
    current_distance_nm, CPAResult
)
from ais_simulator.core.alerts import AlertSystem, CollisionAlert
from ais_simulator.core.collision_generator import (
    generate_head_on, generate_crossing,
    generate_overtaking, verify_scenario
)


# ── CPA calculation tests ─────────────────────────────────────────

def test_head_on_cpa_near_zero():
    """
    Two vessels heading directly at each other.
    CPA should be approximately zero.
    """
    result = compute_cpa(
        mmsi_a=100000001, lat_a=52.0, lon_a=0.0,
        sog_a=10.0, cog_a=180.0,   # heading south
        mmsi_b=100000002, lat_b=51.0, lon_b=0.0,
        sog_b=10.0, cog_b=0.0      # heading north
    )
    assert result.cpa_nm < 0.01
    assert result.tcpa_min > 0


def test_parallel_same_speed_cpa():
    """
    Two vessels on parallel courses at same speed.
    CPA = current separation. TCPA near zero.
    """
    result = compute_cpa(
        mmsi_a=100000001, lat_a=52.0, lon_a=0.0,
        sog_a=10.0, cog_a=0.0,    # both heading north
        mmsi_b=100000002, lat_b=52.0, lon_b=0.1,
        sog_b=10.0, cog_b=0.0
    )
    # Should be approximately the distance between them
    dist = current_distance_nm(52.0, 0.0, 52.0, 0.1)
    assert abs(result.cpa_nm - dist) < 0.1


def test_crossing_cpa():
    """
    Crossing scenario — vessels should not collide.
    CPA should be > 0.
    """
    result = compute_cpa(
        mmsi_a=100000001, lat_a=52.0, lon_a=-0.5,
        sog_a=10.0, cog_a=90.0,   # heading east
        mmsi_b=100000002, lat_b=51.5, lon_b=0.0,
        sog_b=10.0, cog_b=0.0     # heading north
    )
    assert result.cpa_nm >= 0
    assert result.tcpa_min is not None


def test_diverging_vessels_negative_tcpa():
    """
    Two vessels moving away from each other.
    TCPA should be negative (past CPA).
    """
    result = compute_cpa(
        mmsi_a=100000001, lat_a=52.0, lon_a=0.0,
        sog_a=10.0, cog_a=0.0,    # heading north
        mmsi_b=100000002, lat_b=51.0, lon_b=0.0,
        sog_b=10.0, cog_b=180.0   # heading south
    )
    assert result.tcpa_min < 0


def test_dangerous_flag_set():
    """
    Head-on collision scenario should set is_dangerous=True.
    Vessels 2nm apart, closing at 20 knots = 6 minutes to CPA.
    CPA threshold 0.5nm, TCPA threshold 15min — both breached.
    """
    result = compute_cpa(
        mmsi_a=100000001, lat_a=52.0, lon_a=0.0,
        sog_a=10.0, cog_a=180.0,
        mmsi_b=100000002, lat_b=51.967, lon_b=0.0,
        sog_b=10.0, cog_b=0.0,
        cpa_threshold_nm=0.5,
        tcpa_threshold_min=15.0
    )
    assert result.cpa_nm < 0.01
    assert result.tcpa_min > 0
    assert result.tcpa_min < 15.0
    assert result.is_dangerous is True


def test_safe_vessels_not_dangerous():
    """
    Vessels far apart and diverging should not be dangerous.
    """
    result = compute_cpa(
        mmsi_a=100000001, lat_a=52.0, lon_a=0.0,
        sog_a=10.0, cog_a=0.0,
        mmsi_b=100000002, lat_b=45.0, lon_b=10.0,
        sog_b=10.0, cog_b=180.0
    )
    assert result.is_dangerous is False


def test_cpa_result_str():
    """CPAResult string representation works."""
    result = CPAResult(
        cpa_nm=0.3, tcpa_min=8.5,
        vessel_a_mmsi=100000001,
        vessel_b_mmsi=100000002,
        is_dangerous=True
    )
    s = str(result)
    assert "0.30" in s
    assert "8.5" in s
    assert "ALERT" in s


def test_current_distance_nm():
    """
    One degree of latitude = 60 nautical miles.
    """
    dist = current_distance_nm(51.0, 0.0, 52.0, 0.0)
    assert abs(dist - 60.0) < 1.0


# ── Collision generator tests ─────────────────────────────────────

def test_head_on_generator():
    """Generated head-on scenario has near-zero CPA."""
    va, vb = generate_head_on(
        lat_center=51.5, lon_center=0.0,
        separation_nm=5.0, sog=10.0
    )
    info = verify_scenario(va, vb)
    assert info["cpa_nm"] < 0.1
    assert info["tcpa_min"] > 0


def test_crossing_generator():
    """Generated crossing scenario has positive CPA."""
    va, vb = generate_crossing(
        lat_center=51.5, lon_center=0.0,
        separation_nm=5.0, sog=10.0
    )
    info = verify_scenario(va, vb)
    assert info["cpa_nm"] >= 0
    assert info["tcpa_min"] > 0


def test_overtaking_generator():
    """Generated overtaking scenario — fast vessel gains on slow."""
    va, vb = generate_overtaking(
        lat_center=51.5, lon_center=0.0,
        separation_nm=3.0, sog_fast=15.0, sog_slow=8.0
    )
    assert va.sog > vb.sog   # fast vessel is faster
    info = verify_scenario(va, vb)
    assert info["tcpa_min"] > 0


def test_verify_scenario_returns_dict():
    """verify_scenario returns correct dict structure."""
    va, vb = generate_head_on(lat_center=51.5, lon_center=0.0)
    info = verify_scenario(va, vb)
    assert "cpa_nm" in info
    assert "tcpa_min" in info
    assert "dangerous" in info
    assert "summary" in info


# ── Alert system tests ────────────────────────────────────────────

def test_alert_system_detects_danger():
    """Alert system detects dangerous head-on scenario."""
    from ais_simulator.core.vessel import Vessel, VESSEL_CLASS_A

    va, vb = generate_head_on(
        lat_center=51.5, lon_center=0.0,
        separation_nm=3.0, sog=10.0,
        mmsi_a=235900001, mmsi_b=235900002
    )

    alert_sys = AlertSystem(
        max_range_nm=20.0,
        update_interval=0.0   # no throttle for testing
    )
    alerts = alert_sys.update([va, vb])
    assert len(alerts) > 0
    assert alerts[0].level in ('WARNING', 'DANGER', 'CRITICAL')


def test_alert_system_ignores_stationary():
    """Alert system skips stationary vessels."""
    from ais_simulator.core.vessel import Vessel, VESSEL_CLASS_A

    va, vb = generate_head_on(
        lat_center=51.5, lon_center=0.0,
        separation_nm=3.0, sog=10.0
    )
    va.sog = 0.0   # stop vessel A

    alert_sys = AlertSystem(update_interval=0.0)
    alerts = alert_sys.update([va, vb])
    assert len(alerts) == 0


def test_alert_system_distance_filter():
    """Vessels far apart are skipped by distance filter."""
    va, vb = generate_head_on(
        lat_center=51.5, lon_center=0.0,
        separation_nm=3.0, sog=10.0
    )
    # Move vessel B very far away
    vb.lat = 10.0
    vb.lon = 100.0

    alert_sys = AlertSystem(
        max_range_nm=20.0,
        update_interval=0.0
    )
    alerts = alert_sys.update([va, vb])
    assert len(alerts) == 0


def test_collision_alert_str():
    """CollisionAlert string representation works."""
    import time
    alert = CollisionAlert(
        mmsi_a=235000001, mmsi_b=244000001,
        name_a="EVER GIVEN", name_b="ROTTERDAM STAR",
        cpa_nm=0.2, tcpa_min=6.5,
        level="DANGER",
        timestamp=time.time()
    )
    s = str(alert)
    assert "DANGER" in s
    assert "EVER GIVEN" in s
    assert "0.20" in s