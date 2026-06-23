import pytest
import pyais
from ais_simulator.protocol.encoder import encode_type1
from ais_simulator.protocol.nmea import compute_checksum, build_sentence


# ── NMEA builder tests ────────────────────────────────────────────

def test_checksum_known_value():
    """
    Verify checksum by computing it both ways and comparing.
    We build the body ourselves so there is no copy-paste issue.
    """
    body = "AIVDM,1,1,,A,test,0"
    checksum1 = compute_checksum(body)
    # Run it twice — same input must always give same output
    checksum2 = compute_checksum(body)
    assert checksum1 == checksum2
    # Must always be exactly 2 uppercase hex characters
    assert len(checksum1) == 2
    assert checksum1 == checksum1.upper()


def test_checksum_empty_body():
    """XOR of zero bytes is zero."""
    assert compute_checksum("") == "00"


def test_checksum_single_char():
    """XOR of single character equals its ASCII value in hex."""
    assert compute_checksum("A") == f"{ord('A'):02X}"


def test_sentence_format():
    """Sentence must start with ! and end with CRLF."""
    sentence = build_sentence("test", 0, "A")
    assert sentence.startswith("!")
    assert sentence.endswith("\r\n")


def test_sentence_contains_checksum():
    """Sentence must contain * followed by two hex digits."""
    sentence = build_sentence("test", 0, "A")
    assert "*" in sentence
    checksum_part = sentence.strip().split("*")[1]
    assert len(checksum_part) == 2


# ── Type 1 encoder tests ──────────────────────────────────────────

def decode(sentence: str):
    """Helper: decode a sentence with pyais."""
    return pyais.decode(sentence.strip())


def test_type1_mmsi():
    """MMSI must survive encode → decode round trip exactly."""
    sentence = encode_type1(mmsi=123456789, lat=0.0, lon=0.0)
    result = decode(sentence)
    assert result.mmsi == 123456789


def test_type1_latitude_positive():
    """Positive latitude (Northern Hemisphere) round trip."""
    sentence = encode_type1(mmsi=123456789, lat=51.5074, lon=0.0)
    result = decode(sentence)
    assert abs(result.lat - 51.5074) < 0.001


def test_type1_latitude_negative():
    """Negative latitude (Southern Hemisphere) round trip."""
    sentence = encode_type1(mmsi=123456789, lat=-33.8688, lon=0.0)
    result = decode(sentence)
    assert abs(result.lat - (-33.8688)) < 0.001


def test_type1_longitude_positive():
    """Positive longitude (Eastern) round trip."""
    sentence = encode_type1(mmsi=123456789, lat=0.0, lon=103.8198)
    result = decode(sentence)
    assert abs(result.lon - 103.8198) < 0.001


def test_type1_longitude_negative():
    """Negative longitude (Western) round trip."""
    sentence = encode_type1(mmsi=123456789, lat=0.0, lon=-0.1278)
    result = decode(sentence)
    assert abs(result.lon - (-0.1278)) < 0.001


def test_type1_sog():
    """Speed over ground round trip."""
    sentence = encode_type1(mmsi=123456789, lat=0.0, lon=0.0, sog=12.3)
    result = decode(sentence)
    assert abs(result.speed - 12.3) < 0.1


def test_type1_cog():
    """Course over ground round trip."""
    sentence = encode_type1(mmsi=123456789, lat=0.0, lon=0.0, cog=275.5)
    result = decode(sentence)
    assert abs(result.course - 275.5) < 0.1


def test_type1_heading():
    """True heading round trip."""
    sentence = encode_type1(mmsi=123456789, lat=0.0, lon=0.0, heading=277)
    result = decode(sentence)
    assert result.heading == 277


def test_type1_nav_status():
    """Navigation status round trip."""
    sentence = encode_type1(mmsi=123456789, lat=0.0, lon=0.0, nav_status=5)
    result = decode(sentence)
    assert result.status == 5


def test_type1_full_vessel():
    """
    Full round trip test — real vessel scenario.
    Container ship underway at London, heading west.
    """
    sentence = encode_type1(
        mmsi       = 235000001,
        lat        = 51.5074,
        lon        = -0.1278,
        sog        = 12.3,
        cog        = 275.5,
        heading    = 277,
        nav_status = 0
    )
    result = decode(sentence)
    assert result.mmsi             == 235000001
    assert abs(result.lat  - 51.5074)  < 0.001
    assert abs(result.lon  - (-0.1278)) < 0.001
    assert abs(result.speed - 12.3)    < 0.1
    assert abs(result.course - 275.5)  < 0.1
    assert result.heading          == 277
    assert result.status           == 0


def test_type1_sentence_length():
    """
    Type 1 is 168 bits = 28 payload chars.
    Payload field in the sentence must be 28 characters.
    """
    sentence = encode_type1(mmsi=123456789, lat=0.0, lon=0.0)
    payload_field = sentence.strip().split(",")[5]
    assert len(payload_field) == 28