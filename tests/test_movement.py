import math
import pytest
from ais_simulator.core.movement import (
    move_vessel, clamp_position, bearing_to,
    distance_metres, knots_to_metres_per_second,
    update_heading
)


def test_knots_to_mps():
    """1 knot = 0.5144 m/s approximately."""
    result = knots_to_metres_per_second(1.0)
    assert abs(result - 0.5144) < 0.001


def test_stationary_vessel_does_not_move():
    """SOG=0 vessel stays at same position."""
    lat, lon = move_vessel(51.5, -0.1, sog=0.0, cog=0.0, dt_seconds=10)
    assert lat == 51.5
    assert lon == -0.1


def test_vessel_moves_north():
    """Course 0° = due north. Latitude should increase."""
    lat, lon = move_vessel(51.5, 0.0, sog=10.0, cog=0.0, dt_seconds=3600)
    assert lat > 51.5   # moved north
    assert abs(lon - 0.0) < 0.001  # longitude unchanged


def test_vessel_moves_east():
    """Course 90° = due east. Longitude should increase."""
    lat, lon = move_vessel(0.0, 0.0, sog=10.0, cog=90.0, dt_seconds=3600)
    assert lon > 0.0    # moved east
    assert abs(lat - 0.0) < 0.001  # latitude unchanged


def test_vessel_moves_south():
    """Course 180° = due south. Latitude should decrease."""
    lat, lon = move_vessel(51.5, 0.0, sog=10.0, cog=180.0, dt_seconds=3600)
    assert lat < 51.5


def test_vessel_moves_west():
    """Course 270° = due west. Longitude should decrease."""
    lat, lon = move_vessel(0.0, 10.0, sog=10.0, cog=270.0, dt_seconds=3600)
    assert lon < 10.0


def test_distance_in_10_seconds():
    """
    At 12.3 knots for 10 seconds vessel should move ~63 metres.
    Verify by checking position change.
    """
    lat1, lon1 = 51.5074, -0.1278
    lat2, lon2 = move_vessel(lat1, lon1, sog=12.3,
                             cog=90.0, dt_seconds=10)
    dist = distance_metres(lat1, lon1, lat2, lon2)
    assert abs(dist - 63.3) < 2.0   # within 2 metres


def test_antimeridian_crossing_east():
    """Vessel crossing 180° eastward wraps to negative longitude."""
    lat, lon = move_vessel(0.0, 179.99, sog=20.0,
                           cog=90.0, dt_seconds=3600)
    assert -180.0 <= lon <= 180.0


def test_antimeridian_crossing_west():
    """Vessel crossing -180° westward wraps to positive longitude."""
    lat, lon = move_vessel(0.0, -179.99, sog=20.0,
                           cog=270.0, dt_seconds=3600)
    assert -180.0 <= lon <= 180.0


def test_clamp_latitude_north_pole():
    lat, lon = clamp_position(91.0, 0.0)
    assert lat == 90.0


def test_clamp_latitude_south_pole():
    lat, lon = clamp_position(-91.0, 0.0)
    assert lat == -90.0


def test_bearing_north():
    """Bearing from point to point directly north should be 0°."""
    b = bearing_to(51.0, 0.0, 52.0, 0.0)
    assert abs(b - 0.0) < 1.0


def test_bearing_east():
    """Bearing to point directly east should be 90°."""
    b = bearing_to(0.0, 0.0, 0.0, 1.0)
    assert abs(b - 90.0) < 1.0


def test_bearing_south():
    """Bearing to point directly south should be 180°."""
    b = bearing_to(52.0, 0.0, 51.0, 0.0)
    assert abs(b - 180.0) < 1.0


def test_distance_known_value():
    """
    One degree of latitude = 111320 metres approximately.
    """
    d = distance_metres(0.0, 0.0, 1.0, 0.0)
    assert abs(d - 111320) < 500


def test_heading_turns_toward_target():
    """Heading should move toward target heading."""
    new_h, rot = update_heading(
        current_heading            = 0,
        target_heading             = 90,
        max_rot_degrees_per_minute = 10.0,
        dt_seconds                 = 60
    )
    assert new_h > 0    # turned right
    assert new_h <= 90  # did not overshoot


def test_heading_respects_max_rot():
    """
    With max ROT 3°/min and 10 seconds,
    maximum turn = 3 × 10/60 = 0.5 degrees.
    """
    new_h, rot = update_heading(
        current_heading            = 0,
        target_heading             = 90,
        max_rot_degrees_per_minute = 3.0,
        dt_seconds                 = 10
    )
    assert abs(new_h - 0) <= 1   # turned at most 0.5°