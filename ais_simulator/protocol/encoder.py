"""
AIS Message Encoders

Implements ITU-R M.1371-5 message types:
  Type 1  - Class A Position Report (scheduled)
  Type 4  - Base Station Report
  Type 5  - Static and Voyage Related Data (Class A)
  Type 18 - Standard Class B CS Position Report
  Type 21 - Aid-to-Navigation Report
  Type 24 - Class B CS Static Data Report (Parts A and B)
"""

import time

from ais_simulator.protocol.bit_packer import BitPacker
from ais_simulator.protocol.nmea import build_sentence, build_type5_sentences


def encode_type1(
    mmsi,
    lat,
    lon,
    sog=0.0,
    cog=0.0,
    heading=511,
    nav_status=0,
    rot=-128,
    channel="A"
):
    lat_raw = int(round(lat * 600000))
    lon_raw = int(round(lon * 600000))
    sog_raw = int(round(sog * 10))
    cog_raw = int(round(cog * 10))

    p = BitPacker()
    p.write_uint(1,          6)
    p.write_uint(0,          2)
    p.write_uint(mmsi,      30)
    p.write_uint(nav_status, 4)
    p.write_int(rot,         8)
    p.write_uint(sog_raw,   10)
    p.write_uint(0,          1)
    p.write_int(lon_raw,    28)
    p.write_int(lat_raw,    27)
    p.write_uint(cog_raw,   12)
    p.write_uint(heading,    9)
    p.write_uint(60,         6)
    p.write_uint(0,          2)
    p.write_uint(0,          3)
    p.write_uint(0,          1)
    p.write_uint(0,         19)

    assert p.bit_count() == 168, (
        f"Type 1 must be 168 bits, got {p.bit_count()}"
    )

    payload, fill_bits = p.get_payload()
    return build_sentence(payload, fill_bits, channel)


def encode_type4(mmsi, lat, lon, channel="A"):
    now = time.gmtime()
    lat_raw = int(round(lat * 600000))
    lon_raw = int(round(lon * 600000))

    p = BitPacker()
    p.write_uint(4,            6)
    p.write_uint(0,            2)
    p.write_uint(mmsi,        30)
    p.write_uint(now.tm_year, 14)
    p.write_uint(now.tm_mon,   4)
    p.write_uint(now.tm_mday,  5)
    p.write_uint(now.tm_hour,  5)
    p.write_uint(now.tm_min,   6)
    p.write_uint(now.tm_sec,   6)
    p.write_uint(1,            1)
    p.write_int(lon_raw,      28)
    p.write_int(lat_raw,      27)
    p.write_uint(1,            4)
    p.write_uint(0,           10)
    p.write_uint(0,            1)
    p.write_uint(0,           19)

    assert p.bit_count() == 168, (
        f"Type 4 must be 168 bits, got {p.bit_count()}"
    )

    payload, fill_bits = p.get_payload()
    return build_sentence(payload, fill_bits, channel)


def encode_type5(vessel, sequential_id=1):
    p = BitPacker()
    p.write_uint(5,                        6)
    p.write_uint(0,                        2)
    p.write_uint(vessel.mmsi,             30)
    p.write_uint(0,                        2)
    p.write_uint(vessel.imo_number,       30)
    p.write_text(vessel.call_sign,         7)
    p.write_text(vessel.vessel_name,      20)
    p.write_uint(vessel.ship_type,         8)
    p.write_uint(vessel.dim_bow,           9)
    p.write_uint(vessel.dim_stern,         9)
    p.write_uint(vessel.dim_port,          6)
    p.write_uint(vessel.dim_starboard,     6)
    p.write_uint(1,                        4)
    p.write_uint(0,                        4)
    p.write_uint(0,                        5)
    p.write_uint(0,                        5)
    p.write_uint(0,                        6)
    p.write_uint(int(vessel.draught * 10), 8)
    p.write_text(vessel.destination,      20)
    p.write_uint(0,                        1)
    p.write_uint(0,                        1)
    p.write_uint(0,                        2)

    assert p.bit_count() == 426, (
        f"Type 5 must be 426 bits, got {p.bit_count()}"
    )

    payload, fill_bits = p.get_payload()
    return build_type5_sentences(payload, fill_bits, sequential_id)


def encode_type18(
    mmsi,
    lat,
    lon,
    sog=0.0,
    cog=0.0,
    heading=511,
    channel="A"
):
    lat_raw = int(round(lat * 600000))
    lon_raw = int(round(lon * 600000))
    sog_raw = int(round(sog * 10))
    cog_raw = int(round(cog * 10))

    p = BitPacker()
    p.write_uint(18,       6)
    p.write_uint(0,        2)
    p.write_uint(mmsi,    30)
    p.write_uint(0,        8)
    p.write_uint(sog_raw, 10)
    p.write_uint(0,        1)
    p.write_int(lon_raw,  28)
    p.write_int(lat_raw,  27)
    p.write_uint(cog_raw, 12)
    p.write_uint(heading,  9)
    p.write_uint(60,       6)
    p.write_uint(0,        2)
    p.write_uint(1,        1)
    p.write_uint(1,        1)
    p.write_uint(0,        1)
    p.write_uint(1,        1)
    p.write_uint(0,        1)
    p.write_uint(0,        1)
    p.write_uint(0,        1)
    p.write_uint(0,       20)

    assert p.bit_count() == 168, (
        f"Type 18 must be 168 bits, got {p.bit_count()}"
    )

    payload, fill_bits = p.get_payload()
    return build_sentence(payload, fill_bits, channel)


def encode_type21(
    mmsi,
    name,
    lat,
    lon,
    aton_type=1,
    dim_bow=0,
    dim_stern=0,
    dim_port=0,
    dim_starboard=0,
    off_position=0,
    virtual=0,
    channel="A"
):
    lat_raw = int(round(lat * 600000))
    lon_raw = int(round(lon * 600000))

    p = BitPacker()
    p.write_uint(21,           6)
    p.write_uint(0,            2)
    p.write_uint(mmsi,        30)
    p.write_uint(aton_type,    5)
    p.write_text(name,        20)
    p.write_uint(0,            1)
    p.write_int(lon_raw,      28)
    p.write_int(lat_raw,      27)
    p.write_uint(dim_bow,      9)
    p.write_uint(dim_stern,    9)
    p.write_uint(dim_port,     6)
    p.write_uint(dim_starboard,6)
    p.write_uint(1,            4)
    p.write_uint(60,           6)
    p.write_uint(off_position, 1)
    p.write_uint(0,            8)
    p.write_uint(0,            1)
    p.write_uint(virtual,      1)
    p.write_uint(0,            1)
    p.write_uint(0,            1)

    assert p.bit_count() == 272, (
        f"Type 21 must be 272 bits, got {p.bit_count()}"
    )

    payload, fill_bits = p.get_payload()
    return build_sentence(payload, fill_bits, channel)


def encode_type24a(mmsi, vessel_name, channel="A"):
    p = BitPacker()
    p.write_uint(24,           6)
    p.write_uint(0,            2)
    p.write_uint(mmsi,        30)
    p.write_uint(0,            2)
    p.write_text(vessel_name, 20)
    p.write_uint(0,            8)

    assert p.bit_count() == 168, (
        f"Type 24A must be 168 bits, got {p.bit_count()}"
    )

    payload, fill_bits = p.get_payload()
    return build_sentence(payload, fill_bits, channel)


def encode_type24b(
    mmsi,
    call_sign,
    ship_type,
    dim_bow=0,
    dim_stern=0,
    dim_port=0,
    dim_starboard=0,
    channel="A"
):
    p = BitPacker()
    p.write_uint(24,            6)
    p.write_uint(0,             2)
    p.write_uint(mmsi,         30)
    p.write_uint(1,             2)
    p.write_uint(ship_type,     8)
    p.write_text("@@@@@@@",    7)
    p.write_text(call_sign,     7)
    p.write_uint(dim_bow,       9)
    p.write_uint(dim_stern,     9)
    p.write_uint(dim_port,      6)
    p.write_uint(dim_starboard, 6)
    p.write_uint(0,             6)

    assert p.bit_count() == 168, (
        f"Type 24B must be 168 bits, got {p.bit_count()}"
    )

    payload, fill_bits = p.get_payload()
    return build_sentence(payload, fill_bits, channel)