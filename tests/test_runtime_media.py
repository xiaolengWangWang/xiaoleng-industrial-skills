import unittest
from runtime.layout import topology,poster_regions
from runtime.audio import validate_duration
from runtime.poster import normalize_nodes

class TestMediaContracts(unittest.TestCase):
    def test_forward_links(self):
        for count in range(1,9):
            boxes,links=topology(count)
            self.assertEqual(len(boxes),count)
            self.assertTrue(all(x1<x2 for x1,x2,y in links))
            self.assertTrue(all(a.x2<b.x1 for a,b in zip(boxes,boxes[1:])))
        for count in (0,9):
            with self.assertRaises(ValueError): topology(count)

    def test_all_poster_specs_have_points(self):
        for width,height in ((3840,2160),(2160,3840),(2160,2160)):
            regions=poster_regions(width,height)
            for b in regions.values():
                self.assertTrue(0<=b.x1<b.x2<=width and 0<=b.y1<b.y2<=height)
            p,d=regions["points"],regions["devices"]
            self.assertTrue(p.x1>=d.x2 or p.y1>=d.y2)

    def test_duration_no_truncation(self):
        validate_duration(10,10.02,30)
        for voice in (1,12,float("nan"),0):
            with self.assertRaises(ValueError): validate_duration(10,voice,30)

    def test_manifest_adapter(self):
        node={"asset_id":"plc","display_name":"PLC","state":"comm","state_color":"#06B6D4"}
        self.assertEqual(normalize_nodes([node]),[{"device_id":"plc","label":"PLC","state":"comm"}])
        with self.assertRaises(ValueError): normalize_nodes([{**node,"device_id":"other"}])
