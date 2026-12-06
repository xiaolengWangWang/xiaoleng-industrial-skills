import unittest
from runtime.protocol import validate_modbus_pdu,validate_modbus_exchange,crc16_modbus,parse_opcua_nodeid

class TestExtendedProtocol(unittest.TestCase):
    def test_common_functions(self):
        cases=[("0100000003","010105",[1,0,1]),("0200000003","020102",[0,1,0]),("0300000002","030400010002",[1,2]),("0400000001","04020003",[3]),("0f000000030105","0f00000003",[1,0,1]),("10000000020400010002","1000000002",[1,2])]
        for req,rsp,expected in cases:
            with self.subTest(req=req):
                self.assertEqual(validate_modbus_pdu(bytes.fromhex(req),bytes.fromhex(rsp))["values"],expected)
        for req in ("050000ff00","0600011234"):
            raw=bytes.fromhex(req)
            self.assertEqual(validate_modbus_pdu(raw,raw)["function"],raw[0])
    def test_invalid(self):
        for req,rsp in [("0100000003","010185"),("03ffff0002","030400010002"),("0500000001","0500000001"),("10000000020400010002","1000000001"),("0300000001","8302")]:
            with self.subTest(req=req),self.assertRaises(ValueError):
                validate_modbus_pdu(bytes.fromhex(req),bytes.fromhex(rsp))
    def test_rtu(self):
        def frame(s):
            raw=bytes.fromhex(s)
            return raw+crc16_modbus(raw).to_bytes(2,"little")
        req,rsp=frame("010400000001"),frame("0104020003")
        self.assertEqual(validate_modbus_exchange(req,rsp,"rtu")["values"],[3])
        with self.assertRaises(ValueError):validate_modbus_exchange(req,frame("0204020003"),"rtu")
    def test_nodeid(self):
        self.assertEqual(parse_opcua_nodeid("ns=2;i=42"),(2,"i",42))
        self.assertEqual(parse_opcua_nodeid("s=Motor.Speed"),(0,"s","Motor.Speed"))
        self.assertEqual(parse_opcua_nodeid("b=AQI="),(0,"b",b"\x01\x02"))
        for bad in ("ns=65536;i=1","i=4294967296","i=-1","g=bad","b=***","nsu=urn:test;i=1"):
            with self.assertRaises(ValueError):parse_opcua_nodeid(bad)
