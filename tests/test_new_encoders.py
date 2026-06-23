import pytest
import pyais
from ais_simulator.protocol.encoder import (
    encode_type18, encode_type21,
    encode_type24a, encode_type24b,
    encode_type4
)


def decode(sentence: str):
    return pyais.decode(sentence.strip())


# ── Type 18 tests ─────────────────────────────────────────────────

def test_type18_mmsi():
    s = encode_type18(mmsi=338000001, lat=0.0, lon=0.0)
    r = decode(s)
    assert r.mmsi == 338000001


def test_type18_position():
    s = encode_type18(mmsi=338000001, lat=40.7128, lon=-74.0060)
    r = decode(s)
    assert abs(r.lat - 40.7128) < 0.001
    assert abs(r.lon - (-74.0060)) < 0.001


def test_type18_sog():
    s = encode_type18(mmsi=338000001, lat=0.0, lon=0.0, sog=6.5)
    r = decode(s)
    assert abs(r.speed - 6.5) < 0.1


def test_type18_sentence_length():
    s = encode_type18(mmsi=338000001, lat=0.0, lon=0.0)
    payload = s.strip().split(",")[5]
    assert len(payload) == 28


# ── Type 21 tests ─────────────────────────────────────────────────

def test_type21_mmsi():
    s = encode_type21(
        mmsi=992320001,
        name="TEST BUOY",
        lat=51.5, lon=0.5
    )
    r = decode(s)
    assert r.mmsi == 992320001


def test_type21_position():
    s = encode_type21(
        mmsi=992320001,
        name="TEST LIGHT",
        lat=51.3750,
        lon=1.4383
    )
    r = decode(s)
    assert abs(r.lat - 51.3750) < 0.001
    assert abs(r.lon - 1.4383) < 0.001


def test_type21_virtual_flag():
    s = encode_type21(
        mmsi=992320002,
        name="VIRTUAL ATON",
        lat=51.4, lon=1.2,
        virtual=1
    )
    r = decode(s)
    assert r.mmsi == 992320002


# ── Type 24 tests ─────────────────────────────────────────────────

def test_type24a_mmsi():
    s = encode_type24a(mmsi=235100001, vessel_name="SEA BREEZE")
    r = decode(s)
    assert r.mmsi == 235100001


def test_type24b_mmsi():
    s = encode_type24b(
        mmsi=235100001,
        call_sign="MABCD",
        ship_type=37
    )
    r = decode(s)
    assert r.mmsi == 235100001


def test_type24a_sentence_length():
    s = encode_type24a(mmsi=235100001, vessel_name="SEA BREEZE")
    payload = s.strip().split(",")[5]
    assert len(payload) == 28


# ── Type 4 tests ──────────────────────────────────────────────────

def test_type4_mmsi():
    s = encode_type4(mmsi=2320001, lat=51.5, lon=0.0)
    r = decode(s)
    assert r.mmsi == 2320001


def test_type4_position():
    s = encode_type4(mmsi=2320001, lat=51.5000, lon=0.0000)
    r = decode(s)
    assert abs(r.lat - 51.5000) < 0.001
    assert abs(r.lon - 0.0000) < 0.001


def test_type4_sentence_length():
    s = encode_type4(mmsi=2320001, lat=51.5, lon=0.0)
    payload = s.strip().split(",")[5]
    assert len(payload) == 28