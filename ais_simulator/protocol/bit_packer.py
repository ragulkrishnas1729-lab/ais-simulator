class BitPacker:

    def __init__(self):
        self._bits = []

    def write_uint(self, value: int, n_bits: int) -> None:
        if value < 0:
            raise ValueError(f"write_uint got negative value {value}. Use write_int for signed fields.")
        max_val = (1 << n_bits) - 1
        if value > max_val:
            raise ValueError(f"Value {value} does not fit in {n_bits} bits (max {max_val}).")
        for i in range(n_bits - 1, -1, -1):
            self._bits.append((value >> i) & 1)

    def write_int(self, value: int, n_bits: int) -> None:
        min_val = -(1 << (n_bits - 1))
        max_val =  (1 << (n_bits - 1)) - 1
        if not (min_val <= value <= max_val):
            raise ValueError(f"Value {value} out of range for {n_bits}-bit signed field [{min_val}, {max_val}].")
        if value < 0:
            value = (1 << n_bits) + value
        self.write_uint(value, n_bits)

    def write_text(self, text: str, char_count: int) -> None:
        AIS_CHARSET = "@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_ !\"#$%&'()*+,-./0123456789:;<=>?"
        text = text.upper().ljust(char_count, '@')[:char_count]
        for ch in text:
            value = AIS_CHARSET.index(ch) if ch in AIS_CHARSET else 0
            self.write_uint(value, 6)

    def get_payload(self) -> tuple:
        bits = list(self._bits)
        fill_bits = (6 - len(bits) % 6) % 6
        bits.extend([0] * fill_bits)
        payload_chars = []
        for i in range(0, len(bits), 6):
            group = bits[i:i + 6]
            value = 0
            for bit in group:
                value = (value << 1) | bit
            ascii_val = value + 48
            if ascii_val > 87:
                ascii_val += 8
            payload_chars.append(chr(ascii_val))
        return ''.join(payload_chars), fill_bits

    def bit_count(self) -> int:
        return len(self._bits)

    def reset(self) -> None:
        self._bits = []