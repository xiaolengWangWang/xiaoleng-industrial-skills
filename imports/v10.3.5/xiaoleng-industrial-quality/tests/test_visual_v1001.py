import copy, unittest
from PIL import Image, ImageDraw, ImageChops
from test_engine_v10 import v10, ref_mb, subtitle, proto

class TestVisualV1001(unittest.TestCase):
    def test_stages(self):
        for t,stage in [(0,0),(3.5,1),(6,2),(9.5,3),(10,3)]:
            self.assertEqual(v10.packet_stage(t,10)[0],stage)
    def test_field_boxes(self):
        d=ImageDraw.Draw(Image.new('RGB',(16,16)))
        for r in ref_mb.EPISODES[0]['scenes'][0]['cfg']['rows']:
            boxes=v10.packet_layout(d,r['blocks'])
            self.assertEqual(boxes[0][0],64); self.assertEqual(boxes[-1][1],1496)
            self.assertTrue(all(a[1]<b[0] for a,b in zip(boxes,boxes[1:])))
    def test_packet_layout_overflow(self):
        e=copy.deepcopy(ref_mb.EPISODES); b=e[0]['scenes'][0]['cfg']['rows'][0]['blocks'][0]
        e[0]['scenes'][0]['cfg']['rows'][0]['blocks'][0]=(b[0],'测'*200,b[2],b[3])
        with self.assertRaises(ValueError): v10.audit_series('Modbus',e)
    def test_bad_communication(self):
        for value in [None,{}, {'master_kind':'typo','slave_kind':'plc','stage_notes':['测试']*4}]:
            if value is None: continue
            e=copy.deepcopy(ref_mb.EPISODES); e[0]['scenes'][0]['cfg']['communication']=value
            with self.assertRaises(ValueError): v10.audit_series('Modbus',e)
    def test_subtitle_no_loss(self):
        text=ref_mb.EPISODES[0]['scenes'][0]['caption']; lay=subtitle.layout_karaoke_subtitle(None,text,v10.get_font)
        self.assertTrue(lay['fits_box']); self.assertEqual(''.join(t[0] for line,_ in lay['lines'] for t in line),text)
    def test_hard_cut(self):
        a=Image.new('RGB',(30,30),'red'); b=Image.new('RGB',(30,30),'blue')
        self.assertIsNone(ImageChops.difference(v10.blend_shutter_transition(a,b,.5),b).getbbox())

    def test_fc03_exchange(self):
        self.assertEqual(proto.parse_fc03_exchange('01 03 00 00 00 02 C4 0B','01 03 04 01 09 00 00 2B CD'),[265,0])
        p='01 03 02 01 09'; bad=p+' '+proto.crc16_modbus_hex(p)
        with self.assertRaises(ValueError): proto.parse_fc03_exchange('01 03 00 00 00 02 C4 0B',bad)
