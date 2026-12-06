import unittest
from runtime import protocol as p
class TestProtocols(unittest.TestCase):
    def test_rtu(self):
        self.assertEqual(p.crc16_modbus_hex("01 03 00 00 00 02"),"C4 0B")
        self.assertTrue(p.verify_modbus_rtu_frame("01 03 00 00 00 02 C4 0B"))
        self.assertEqual(p.rtu_intervals(115200),(.00075,.00175))
        self.assertEqual(p.parse_fc03_exchange("01 03 00 00 00 02 C4 0B","01 03 04 00 01 00 02 2A 32"),[1,2])
    def test_tcp(self):
        req=bytes.fromhex("00 01 00 00 00 06 01 03 00 00 00 02")
        rsp=bytes.fromhex("00 01 00 00 00 07 01 03 04 00 01 00 02")
        self.assertEqual(p.parse_fc03_tcp_exchange(req,rsp),[1,2])
        for bad in (rsp[:-1],bytes([1])+rsp[1:],rsp[:2]+b"\x00\x01"+rsp[4:]):
            with self.assertRaises(ValueError): p.parse_fc03_tcp_exchange(req,bad)
    def test_float(self):
        self.assertEqual(p.decode_float32([0x3f80,0],"ABCD"),1)
        self.assertEqual(p.decode_float32([0,0x3f80],"CDAB"),1)
    def test_mqtt(self):
        for bad in ("a+","a/#/b","a/b#","$share//a","$share/a+/b"):
            with self.assertRaises(ValueError): p.mqtt_filter(bad)
        self.assertTrue(p.mqtt_matches("factory/#","factory"))
        self.assertTrue(p.mqtt_matches("$share/group/factory/+","factory/device"))
        self.assertFalse(p.mqtt_matches("#","$SYS/health"))
        self.assertTrue(p.mqtt_matches("$SYS/#","$SYS/health"))
        with self.assertRaises(ValueError): p.mqtt_publish_topic("a/+")
    def test_kafka(self):
        self.assertEqual(p.kafka_retention_estimate(100,3,2),600)
        self.assertIsNone(p.kafka_retention_estimate(-1,3,2))
        self.assertTrue(p.kafka_ordering_risk(idempotence=False,retries=1,max_in_flight=2,acks="all"))
        self.assertFalse(p.kafka_ordering_risk(idempotence=True,retries=1,max_in_flight=5,acks="all"))
        with self.assertRaises(ValueError): p.kafka_ordering_risk(idempotence=True,retries=1,max_in_flight=6,acks="all")
