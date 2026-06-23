import pytest
from ais_simulator.protocol.bit_packer import BitPacker


def test_message_type_value():
    p = BitPacker()
    p.write_uint(1, 6)
    payload, fill = p.get_payload()
    assert payload == '1'
    assert fill == 0


def test_168_bits_no_fill():
    p = BitPacker()
    p.write_uint(0, 168)
    payload, fill = p.get_payload()
    assert len(payload) == 28
    assert fill == 0


def test_write_uint_rejects_negative():
    p = BitPacker()
    with pytest.raises(ValueError):
        p.write_uint(-1, 8)


def test_write_uint_rejects_overflow():
    p = BitPacker()
    with pytest.raises(ValueError):
        p.write_uint(256, 8)


def test_write_int_negative():
    p = BitPacker()
    p.write_int(-1, 8)
    assert p.bit_count() == 8


def test_write_int_out_of_range():
    p = BitPacker()
    with pytest.raises(ValueError):
        p.write_int(-129, 8)


def test_fill_bits():
    cases = [(6,0),(7,5),(10,2),(11,1),(12,0),(168,0)]
    for n_bits, expected_fill in cases:
        p = BitPacker()
        p.write_uint(0, n_bits)
        _, fill = p.get_payload()
        assert fill == expected_fill, f"{n_bits} bits gave fill {fill}, expected {expected_fill}"


def test_reset():
    p = BitPacker()
    p.write_uint(255, 8)
    p.reset()
    assert p.bit_count() == 0


def test_write_text_length():
    p = BitPacker()
    p.write_text("EVER GIVEN", 20)
    assert p.bit_count() == 120


def test_write_text_uppercase():
    p1 = BitPacker()
    p2 = BitPacker()
    p1.write_text("hello", 5)
    p2.write_text("HELLO", 5)
    pay1, _ = p1.get_payload()
    pay2, _ = p2.get_payload()
    assert pay1 == pay2