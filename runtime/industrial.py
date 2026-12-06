"""Offline engineering checks, not live device commissioning or protocol stacks."""
import ipaddress
import re
import struct

def parse_s7_db_address(address,*,optimized,db_size):
    if optimized is not False or type(db_size) is not int or db_size<1:
        raise ValueError("explicit non-optimized DB and known size required")
    if not isinstance(address,str) or len(address)>80:
        raise ValueError("invalid S7 address")
    match=re.fullmatch(r"%?DB([1-9][0-9]{0,4})\.DB([XBWD])([0-9]{1,8})(?:\.([0-7]))?",address)
    if not match: raise ValueError("unsupported absolute DB syntax")
    db,kind,byte,bit=match.groups()
    db,byte=int(db),int(byte)
    width={"X":1,"B":1,"W":2,"D":4}[kind]
    if db>65535 or byte+width>db_size or (kind=="X")!=(bit is not None):
        raise ValueError("invalid DB address or byte extent")
    return {"db":db,"offset":byte,"bytes":width,"bit":int(bit) if bit is not None else None}

def decode_s7_scalar(data,kind):
    formats={"INT":">h","UINT":">H","DINT":">i","UDINT":">I","REAL":">f"}
    if kind not in formats or not isinstance(data,bytes) or len(data)!=struct.calcsize(formats[kind]):
        raise ValueError("explicit S7 scalar type and exact byte width required")
    return struct.unpack(formats[kind],data)[0]

def validate_profinet_name(name):
    # Conservative commissioning subset of PI device naming rules.
    if not isinstance(name,str) or not 1<=len(name)<=127:
        raise ValueError("invalid device name length")
    if any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",part) for part in name.split(".")):
        raise ValueError("invalid device name component")
    if re.fullmatch(r"\d+(?:\.\d+){3}",name) or re.match(r"port-[0-9]{3}(?:-|\.|$)",name):
        raise ValueError("reserved or address-like device name")
    return name

def validate_profinet_inventory(devices):
    if not isinstance(devices,list) or not devices: raise ValueError("empty inventory")
    names=set(); ips=set(); macs=set()
    for device in devices:
        name=validate_profinet_name(device["name"])
        ip=ipaddress.IPv4Address(device["ip"])
        mac=device["mac"].lower()
        if not re.fullmatch(r"(?:[0-9a-f]{2}:){5}[0-9a-f]{2}",mac) or int(mac[:2],16)&1 or mac=="00:00:00:00:00:00":
            raise ValueError("invalid unicast MAC")
        if ip.is_unspecified or ip.is_multicast or ip.is_loopback or str(ip)=="255.255.255.255":
            raise ValueError("invalid station IP")
        if name in names or ip in ips or mac in macs:
            raise ValueError("duplicate station identity")
        names.add(name);ips.add(ip);macs.add(mac)
    return len(names)

def ethercat_datagram_diagnostic(expected_wkc,actual_wkc,al_state):
    if any(type(x) is not int or not 0<=x<=65535 for x in (expected_wkc,actual_wkc)) or al_state not in ("INIT","PREOP","SAFEOP","OP"):
        raise ValueError("invalid EtherCAT observation")
    if expected_wkc==0: raise ValueError("expected WKC must come from configured datagram")
    return {"wkc_match":expected_wkc==actual_wkc,"operational":al_state=="OP",
            "data_usable":expected_wkc==actual_wkc and al_state=="OP"}
