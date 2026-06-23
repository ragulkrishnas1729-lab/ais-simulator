import pytest
from ais_simulator.core.vessel import Vessel, SHIP_TYPE_CARGO, NAV_UNDERWAY_ENGINE


def make_vessel(**kwargs):
    """Helper — create a valid vessel with overrideable fields."""
    defaults = dict(
        mmsi        = 235000001,
        vessel_name = "TEST VESSEL",
        call_sign   = "TEST01",
        lat         = 51.5074,
        lon         = -0.1278,
    )
    defaults.update(kwargs)
    return Vessel(**defaults)


def test_valid_vessel_created():
    v = make_vessel()
    assert v.mmsi == 235000001
    assert v.vessel_name == "TEST VESSEL"


def test_invalid_mmsi_too_short():
    with pytest.raises(ValueError, match="MMSI"):
        make_vessel(mmsi=12345678)   # 8 digits — invalid


def test_invalid_mmsi_too_long():
    with pytest.raises(ValueError, match="MMSI"):
        make_vessel(mmsi=1234567890)  # 10 digits — invalid


def test_vessel_name_too_long():
    with pytest.raises(ValueError, match="Vessel name"):
        make_vessel(vessel_name="A" * 21)   # 21 chars — too long


def test_call_sign_too_long():
    with pytest.raises(ValueError, match="Call sign"):
        make_vessel(call_sign="ABCDEFGH")   # 8 chars — too long


def test_invalid_latitude():
    with pytest.raises(ValueError, match="Latitude"):
        make_vessel(lat=91.0)


def test_invalid_longitude():
    with pytest.raises(ValueError, match="Longitude"):
        make_vessel(lon=181.0)


def test_update_position():
    v = make_vessel()
    v.update_position(lat=48.8566, lon=2.3522, sog=5.0, cog=90.0, heading=90)
    assert abs(v.lat - 48.8566) < 0.0001
    assert v.sog == 5.0


def test_is_moving_true():
    v = make_vessel()
    v.sog = 5.0
    assert v.is_moving() is True


def test_is_moving_false():
    v = make_vessel()
    v.sog = 0.0
    assert v.is_moving() is False


def test_str_representation():
    v = make_vessel()
    result = str(v)
    assert "235000001" in result
    assert "TEST VESSEL" in result