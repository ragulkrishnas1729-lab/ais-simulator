def compute_checksum(body: str) -> str:
    """
    Compute NMEA 0183 XOR checksum.
    body = everything between '!' and '*' (not including either).
    Returns two uppercase hex digits.
    """
    checksum = 0
    for ch in body:
        checksum ^= ord(ch)
    return f"{checksum:02X}"


def build_sentence(payload: str, fill_bits: int, channel: str = "A") -> str:
    """
    Wrap an AIS payload in a complete NMEA 0183 VDM sentence.
    Returns complete sentence ending with CRLF.
    """
    body = f"AIVDM,1,1,,{channel},{payload},{fill_bits}"
    checksum = compute_checksum(body)
    return f"!{body}*{checksum}\r\n"


def build_type5_sentences(payload: str, fill_bits: int,
                          sequential_id: int = 1) -> tuple:
    """
    Split a Type 5 payload into two NMEA sentences.
    Returns tuple of (sentence1, sentence2) both ending with CRLF.
    """
    part1 = payload[:28]
    part2 = payload[28:]
    sid   = sequential_id

    body1     = f"AIVDM,2,1,{sid},B,{part1},0"
    cs1       = compute_checksum(body1)
    sentence1 = f"!{body1}*{cs1}\r\n"

    body2     = f"AIVDM,2,2,{sid},B,{part2},{fill_bits}"
    cs2       = compute_checksum(body2)
    sentence2 = f"!{body2}*{cs2}\r\n"

    return sentence1, sentence2