#!/usr/bin/env python3
"""
v10_protocol.py — Industrial Protocol Verification Utilities (Modbus CRC-16, Bit Matrix, Byte Alignment).
"""

def crc16_modbus(data: bytes) -> int:
    """Compute standard Modbus RTU CRC-16 (poly 0xA001, init 0xFFFF)."""
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            if crc & 1:
                crc = (crc >> 1) ^ 0xA001
            else:
                crc >>= 1
    return crc

def crc16_modbus_hex(hex_payload: str) -> str:
    """Return little-endian 2-byte Modbus CRC16 hex string (e.g. '01 03 00 00 00 02' -> 'C4 0B')."""
    raw = bytes.fromhex(hex_payload.replace(" ", ""))
    crc = crc16_modbus(raw)
    lo, hi = crc & 0xFF, (crc >> 8) & 0xFF
    return f"{lo:02X} {hi:02X}"

def verify_modbus_rtu_frame(full_hex: str) -> bool:
    """Verify a complete Modbus RTU hex frame including trailing 2-byte CRC16."""
    try:
        raw = bytes.fromhex(full_hex)
    except (ValueError, TypeError):
        return False
    if len(raw) < 4:
        return False
    expected = crc16_modbus(raw[:-2])
    actual = raw[-2] | (raw[-1] << 8)
    return expected == actual

def derive_active_bits(value: int, width: int = 16) -> list:
    """Derive active bit indices (LSB=0 .. MSB=width-1) strictly from integer value."""
    if type(width) is not int or not 1 <= width <= 64 or type(value) is not int or not 0 <= value < (1 << width):
        raise ValueError("state word out of range")
    return [bit for bit in range(width) if (value >> bit) & 1]


def parse_fc03_exchange(request_hex: str, response_hex: str) -> list[int]:
    """Decode a successful RTU FC03 pair; reject CRC, station, length and count mismatches."""
    if not verify_modbus_rtu_frame(request_hex) or not verify_modbus_rtu_frame(response_hex):
        raise ValueError('FC03 exchange CRC mismatch')
    req, rsp = bytes.fromhex(request_hex), bytes.fromhex(response_hex)
    if len(req)!=8 or len(rsp)<7 or req[1]!=3 or rsp[1]!=3 or not 1<=req[0]<=247 or req[0]!=rsp[0]:
        raise ValueError('not a matching successful FC03 RTU pair')
    start=int.from_bytes(req[2:4],'big'); quantity=int.from_bytes(req[4:6],'big')
    if not 1<=quantity<=125 or start+quantity>65536 or rsp[2]!=quantity*2 or len(rsp)!=quantity*2+5:
        raise ValueError('FC03 register quantity or response byte count mismatch')
    return [int.from_bytes(rsp[i:i+2],'big') for i in range(3,3+quantity*2,2)]

# Modbus Application Protocol V1.1b3 logical data model; function codes decimal.
DATA_AREAS = {
    'coil': ('线圈', '0x', 1, '读写', (1,), (5, 15)),
    'discrete_input': ('离散输入', '1x', 1, '只读', (2,), ()),
    'input_register': ('输入寄存器', '3x', 16, '只读', (4,), ()),
    'holding_register': ('保持寄存器', '4x', 16, '读写', (3,), (6, 16)),
}

def validate_data_operation(area, operation, function_code, value):
    """Validate the supported introductory read/write functions, not all Modbus FCs."""
    if not isinstance(area, str) or area not in DATA_AREAS:
        raise ValueError('unknown Modbus logical data area')
    _, _, width, _, reads, writes = DATA_AREAS[area]
    if operation not in ('read', 'write') or type(function_code) is not int or function_code not in (reads if operation == 'read' else writes):
        raise ValueError('function code conflicts with data area/access direction')
    if type(value) is not int or not 0 <= value < (1 << width):
        raise ValueError(f'value outside {width}-bit range')
    return width
