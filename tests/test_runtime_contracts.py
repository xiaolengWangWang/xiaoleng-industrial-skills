import unittest
from runtime.contracts import validate
from jsonschema import ValidationError
class TestSchema(unittest.TestCase):
    def test_knowledge(self):
        good={"schema_version":"1.0","slug":"fc03","title":"Modbus","subtitle":"FC03","version":"V1.1b3","scope":"RTU","points":["CRC"],"references":["https://www.modbus.org/"]}
        self.assertEqual(validate("knowledge",good),good)
        for bad in ({**good,"schema_version":"2.0"},{**good,"slug":"../bad"},{**good,"points":[]},{**good,"version":" "},{**good,"unexpected":1}):
            with self.assertRaises(ValidationError):validate("knowledge",bad)
    def test_timeline_nonfinite(self):
        with self.assertRaises(ValueError):validate("timeline",{"duration_s":float("nan")})
