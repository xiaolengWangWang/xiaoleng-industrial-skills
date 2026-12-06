"""V10.0.2 general-purpose scene and protocol regression tests."""
import copy, unittest
from PIL import Image,ImageDraw,ImageChops
from test_engine_v10 import v10,proto,subtitle
import v10_animation as anim
import v10_layout as layout
import reference_modbus_intro_v10 as intro

class TestVisualV1002(unittest.TestCase):
    def cfg(self,i): return copy.deepcopy(intro.EPISODES[0]['scenes'][i]['cfg'])
    def test_registered_and_valid_intro(self):
        self.assertEqual(len(v10.SCENE_REGISTRY),14)
        self.assertTrue(v10.audit_series('Modbus',intro.EPISODES,kw_amber=intro.KW_AMBER,kw_cyan=intro.KW_CYAN))
    def test_modbus_data_access(self):
        for area,(_,_,width,_,reads,writes) in proto.DATA_AREAS.items():
            for fc in reads: self.assertEqual(proto.validate_data_operation(area,'read',fc,0),width)
            for fc in writes: self.assertEqual(proto.validate_data_operation(area,'write',fc,(1<<width)-1),width)
        for args in [('discrete_input','write',5,1),('input_register','write',6,1),('coil','write',5,2),('holding_register','write',6,65536),('holding_register','read',4,1),('coil','read',True,1),('coil','read',1,True)]:
            with self.subTest(args=args), self.assertRaises(ValueError): proto.validate_data_operation(*args)
    def test_polling_order_and_timeout(self):
        stations=self.cfg(1)['stations']; dur=12
        for t,expected in [(0,(0,'request')),(1.7,(0,'wait')),(3,(0,'response')),(4,(1,'request')),(7,(1,'timeout')),(8,(2,'request')),(11,(2,'response')),(12,(2,'response'))]:
            self.assertEqual(anim.polling_phase(stations,t,dur)[:2],expected)
    def test_no_duplicate_or_broadcast(self):
        for bad in (0,248,True,1):
            cfg=self.cfg(1);cfg['stations'][1]['id']=bad
            with self.assertRaises(ValueError): anim.validate_config('sequential_polling',cfg)
    def test_bad_outcome(self):
        cfg=self.cfg(1);cfg['stations'][1]['outcome']='unknown'
        with self.assertRaises(ValueError): anim.validate_config('sequential_polling',cfg)
    def test_bad_showcase_kind(self):
        cfg=self.cfg(0); cfg['devices'][0]['kind']='typo'
        with self.assertRaises((ValueError,KeyError)): anim.validate_config('device_showcase',cfg)
    def test_matrix_missing_area(self):
        cfg=self.cfg(2);cfg['entries'][0]['area']='holding_register'
        with self.assertRaises(ValueError): anim.validate_config('register_matrix',cfg)
    def test_audit_rejects_illegal_write(self):
        eps=copy.deepcopy(intro.EPISODES); eps[0]['scenes'][2]['cfg']['entries'][1]['operation']='write'
        with self.assertRaises(ValueError): v10.audit_series('Modbus',eps)
    def test_measured_layout_rejects_overflow(self):
        eps=copy.deepcopy(intro.EPISODES); eps[0]['scenes'][0]['cfg']['devices'][0]['label']='测试'*300
        with self.assertRaises(ValueError): v10.audit_series('Modbus',eps)
    def test_balanced_subtitle(self):
        s='工业通信协议通过统一规则连接现场设备，采集数据并进行控制。'
        lay=subtitle.layout_karaoke_subtitle(None,s,v10.get_font,max_w=900)
        self.assertTrue(lay['fits_box']);self.assertEqual(''.join(t[0] for line,_ in lay['lines'] for t in line),s)
        self.assertTrue(all(''.join(t[0] for t in line).lstrip()[0] not in '，。！？' for line,_ in lay['lines']))
    def test_dynamic_render_all_new_modes(self):
        for sc in intro.EPISODES[0]['scenes'][:3]:
            imgs=[]
            for t in (0.,.8):
                im=Image.new('RGB',(v10.W,v10.H),v10.DARK)
                v10.SCENE_REGISTRY[sc['mode']](im,ImageDraw.Draw(im),sc['cfg'],t,t,1.,{'cue':{'dur':1.}});imgs.append(im)
            self.assertIsNotNone(ImageChops.difference(*imgs).getbbox(),sc['mode'])
    def test_path_travel(self):
        self.assertEqual(anim.path_point([(0,0),(0,10),(10,10)],.75),(5.,10.))
