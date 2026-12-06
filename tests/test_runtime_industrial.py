import unittest
from runtime.industrial import *
class TestIndustrial(unittest.TestCase):
    def test_s7(self):
        self.assertEqual(parse_s7_db_address("DB1.DBX2.7",optimized=False,db_size=3)["bit"],7)
        self.assertEqual(decode_s7_scalar(b"\xff\xff","INT"),-1)
        for addr,opt,size in [("DB1.DBD2",False,5),("DB1.DBX0.8",False,10),("DB1.DBW0",True,10),("DB1.DBB0.1",False,10)]:
            with self.assertRaises(ValueError):parse_s7_db_address(addr,optimized=opt,db_size=size)
    def test_profinet(self):
        row={"name":"remote-io.a","ip":"192.168.1.10","mac":"02:00:00:00:00:01"}
        self.assertEqual(validate_profinet_inventory([row]),1)
        with self.assertRaises(ValueError):validate_profinet_inventory([row,row])
        for bad in ("Upper","a..b","192.168.1.10","-bad","a"*64):
            with self.assertRaises(ValueError):validate_profinet_name(bad)
    def test_ethercat(self):
        self.assertTrue(ethercat_datagram_diagnostic(3,3,"OP")["data_usable"])
        self.assertFalse(ethercat_datagram_diagnostic(3,2,"OP")["data_usable"])
        self.assertFalse(ethercat_datagram_diagnostic(3,3,"SAFEOP")["data_usable"])
        with self.assertRaises(ValueError):ethercat_datagram_diagnostic(0,0,"OP")
