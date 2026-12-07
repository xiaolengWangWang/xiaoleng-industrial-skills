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
    if not 4 <= len(raw) <= 256:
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

# CRC alone is not semantic validation. The following functions validate selected
# application-layer exchanges; unsupported functions must be reviewed separately.
import struct

def parse_mbap(frame: bytes):
    if not isinstance(frame, bytes) or not 8 <= len(frame) <= 260:
        raise ValueError("invalid Modbus TCP ADU length")
    transaction, protocol, length, unit = struct.unpack(">HHHB", frame[:7])
    if protocol != 0 or not 2 <= length <= 254 or length != len(frame)-6:
        raise ValueError("invalid MBAP protocol or length")
    return transaction, unit, frame[7:]

def parse_fc03_tcp_exchange(request: bytes, response: bytes):
    tx, unit, pdu = parse_mbap(request)
    rx, other_unit, reply = parse_mbap(response)
    if tx != rx or unit != other_unit or len(pdu)!=5 or pdu[0]!=3 or reply[0]!=3:
        raise ValueError("not a matching successful FC03 TCP exchange")
    start, count = struct.unpack(">HH", pdu[1:])
    if not 1<=count<=125 or start+count>65536 or len(reply)!=2+count*2 or reply[1]!=count*2:
        raise ValueError("FC03 quantity/byte count mismatch")
    return list(struct.unpack(">"+"H"*count, reply[2:]))

def decode_float32(registers, order):
    if len(registers)!=2 or any(type(v) is not int or not 0<=v<=65535 for v in registers):
        raise ValueError("two uint16 registers required")
    if order not in ("ABCD","BADC","CDAB","DCBA"):
        raise ValueError("explicit vendor byte order required")
    raw=struct.pack(">HH",*registers)
    canonical=bytes(raw[order.index(ch)] for ch in "ABCD")
    return struct.unpack(">f",canonical)[0]

def rtu_intervals(baud, bits_per_character=11):
    if type(baud) is not int or baud<=0 or type(bits_per_character) is not int or bits_per_character not in (10,11,12):
        raise ValueError("invalid serial framing")
    if baud>19200:
        return .00075,.00175
    return 1.5*bits_per_character/baud,3.5*bits_per_character/baud

def _mqtt_string(value):
    if not isinstance(value,str) or not value or "\x00" in value:
        raise ValueError("invalid MQTT string")
    if len(value.encode("utf-8"))>65535:
        raise ValueError("MQTT UTF-8 string too long")
    return value

def mqtt_filter(value, version="5.0"):
    value=_mqtt_string(value)
    if version not in ("3.1.1","5.0"):
        raise ValueError("unsupported MQTT version")
    if value.startswith("$share/") and version=="5.0":
        parts=value.split("/",2)
        if len(parts)!=3 or not parts[1] or any(c in parts[1] for c in "+#") or not parts[2]:
            raise ValueError("invalid shared subscription")
        value=parts[2]
    levels=value.split("/")
    for i,level in enumerate(levels):
        if "+" in level and level!="+":
            raise ValueError("plus must occupy a complete level")
        if "#" in level and (level!="#" or i!=len(levels)-1):
            raise ValueError("hash must occupy the final level")
    return value

def mqtt_publish_topic(value):
    value=_mqtt_string(value)
    if "+" in value or "#" in value:
        raise ValueError("wildcards forbidden in publish topic")
    return value

def mqtt_matches(filter_value,topic,version="5.0"):
    f=mqtt_filter(filter_value,version)
    t=mqtt_publish_topic(topic)
    if t.startswith("$") and f[0] in "+#":
        return False
    levels=t.split("/")
    i=0
    for level in f.split("/"):
        if level=="#":
            return True
        if i>=len(levels) or (level!="+" and level!=levels[i]):
            return False
        i+=1
    return i==len(levels)

def kafka_retention_estimate(retention_bytes,partitions,replicas):
    if any(type(v) is not int for v in (retention_bytes,partitions,replicas)) or retention_bytes < -1 or partitions<1 or replicas<1:
        raise ValueError("invalid Kafka retention inputs")
    return None if retention_bytes==-1 else retention_bytes*partitions*replicas

def kafka_ordering_risk(*,idempotence,retries,max_in_flight,acks):
    if type(idempotence) is not bool or type(retries) is not int or retries<0 or type(max_in_flight) is not int or max_in_flight<1:
        raise ValueError("invalid Kafka producer configuration")
    if idempotence and (retries==0 or max_in_flight>5 or acks not in ("all",-1)):
        raise ValueError("incompatible idempotent producer settings")
    return not idempotence and retries>0 and max_in_flight>1

def validate_modbus_pdu(request, response):
    """Validate common successful read/write exchanges, offline only."""
    if not isinstance(request,bytes) or not isinstance(response,bytes) or not 1<=len(request)<=253 or not 1<=len(response)<=253:
        raise ValueError("invalid PDU")
    fc=request[0]
    if fc not in (1,2,3,4,5,6,15,16) or response[0]!=fc:
        raise ValueError("unsupported or mismatched function")
    if len(request)<5:
        raise ValueError("short request")
    start,value=struct.unpack(">HH",request[1:5])
    if fc in (5,6):
        if len(request)!=5 or response!=request or (fc==5 and value not in (0,0xff00)):
            raise ValueError("invalid single write or echo")
        return {"function":fc,"address":start,"value":value}
    limit={1:2000,2:2000,3:125,4:125,15:1968,16:123}[fc]
    if not 1<=value<=limit or start+value>65536:
        raise ValueError("invalid address range or quantity")
    size=(value+7)//8 if fc in (1,2,15) else value*2
    if fc in (1,2,3,4):
        if len(request)!=5 or len(response)!=size+2 or response[1]!=size:
            raise ValueError("invalid read byte count")
        data=response[2:]
    else:
        if len(request)!=size+6 or request[5]!=size or response!=request[:5]:
            raise ValueError("invalid multiple write or echo")
        data=request[6:]
    if fc in (1,2,15):
        if value%8 and data[-1]>>(value%8):
            raise ValueError("nonzero padding bits")
        values=[(data[i//8]>>(i%8))&1 for i in range(value)]
    else:
        values=list(struct.unpack(">"+"H"*value,data))
    return {"function":fc,"address":start,"values":values}

def validate_modbus_exchange(request,response,transport):
    if transport=="tcp":
        tx,unit,pdu=parse_mbap(request)
        rx,other,reply=parse_mbap(response)
        if (tx,unit)!=(rx,other):
            raise ValueError("transaction or unit mismatch")
    elif transport=="rtu":
        if not all(isinstance(x,bytes) and verify_modbus_rtu_frame(x.hex()) for x in (request,response)):
            raise ValueError("invalid RTU CRC or length")
        if not 1<=request[0]<=247 or request[0]!=response[0]:
            raise ValueError("invalid unicast station")
        pdu,reply=request[1:-2],response[1:-2]
    else:
        raise ValueError("unsupported transport")
    return validate_modbus_pdu(pdu,reply)

def parse_opcua_nodeid(value):
    """Restricted local NodeId textual subset; not ExpandedNodeId or server validation."""
    import re
    import uuid
    import base64
    import binascii
    if not isinstance(value,str) or len(value)>4096:
        raise ValueError("invalid NodeId")
    match=re.fullmatch(r"(?:ns=([0-9]{1,5});)?([isgb])=(.+)",value)
    if not match:
        raise ValueError("unsupported NodeId syntax")
    ns,kind,identifier=match.groups()
    ns=int(ns or 0)
    if ns>65535:
        raise ValueError("namespace index out of range")
    if kind=="i":
        if not re.fullmatch(r"[0-9]{1,10}",identifier) or int(identifier)>4294967295:
            raise ValueError("numeric identifier out of range")
        identifier=int(identifier)
    elif kind=="g":
        if not re.fullmatch(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}",identifier):
            raise ValueError("invalid GUID")
        identifier=str(uuid.UUID(identifier))
    elif kind=="b":
        try:
            identifier=base64.b64decode(identifier,validate=True)
        except binascii.Error as exc:
            raise ValueError("invalid opaque identifier") from exc
    elif any(ord(ch)<32 or ord(ch)==127 for ch in identifier):
        raise ValueError("control character in string identifier")
    return ns,kind,identifier
