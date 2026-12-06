"""V10.3.0 additional regression tests; independent of previous test count."""
import copy, tempfile, unittest, subprocess, shutil
from pathlib import Path
from test_engine_v10 import v10, audit, audio, proto, poster, tmpl_mqtt, ref_mb, _write_test_wav
import v10_quality as quality

class TestV103(unittest.TestCase):
    def audit(self, eps):
        return v10.audit_series('test',eps)
    def test_missing_caption(self):
        eps=copy.deepcopy(tmpl_mqtt.EPISODES); del eps[0]['scenes'][0]['caption']
        with self.assertRaises(ValueError): self.audit(eps)
    def test_bad_num_type(self):
        eps=copy.deepcopy(tmpl_mqtt.EPISODES); eps[0]['num']=[]
        with self.assertRaises(ValueError): self.audit(eps)
    def test_unknown_glyph(self):
        self.assertTrue(quality.missing_glyphs('\U0010ffff',v10.get_font(30)))
    def test_packet_blocks_missing(self):
        eps=copy.deepcopy(ref_mb.EPISODES); del eps[0]['scenes'][0]['cfg']['rows'][0]['blocks']
        with self.assertRaises(ValueError): self.audit(eps)
    def test_packet_display_crc_mismatch(self):
        eps=copy.deepcopy(ref_mb.EPISODES); eps[0]['scenes'][0]['cfg']['rows'][0]['blocks'][0]=('02','站号 1B',155,v10.CYAN)
        with self.assertRaises(ValueError): self.audit(eps)
    def test_invalid_word(self):
        for value in (-1,65536,True,1.1):
            with self.assertRaises(ValueError): proto.derive_active_bits(value)
    def test_audio_missing(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError): audio.prepare_audio(td,tmpl_mqtt.EPISODES[0],Path(td)/'audio.wav')
    @unittest.skipUnless(shutil.which('ffmpeg'),'ffmpeg required')
    def test_pcm_timeline(self):
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td)/'TEST'; folder.mkdir()
            ep={'code':'TEST','scenes':[{'caption':'测试甲'},{'caption':'测试乙'}]}
            for i,d in enumerate((1.123,1.531),1): _write_test_wav(folder/f'{i:02d}.wav',d,.25)
            cues,dur,path=audio.prepare_audio(td,ep,Path(td)/'timeline.wav')
            self.assertAlmostEqual(cues[0]['start'],1.00,places=5)
            self.assertAlmostEqual(cues[1]['start']-cues[0]['end'],.25,places=5)
            self.assertAlmostEqual(dur,4.404,places=3)
            self.assertTrue(audio.inspect_audio_quality(path,expected_dur=dur,max_dur_diff=.002)['ok'])
    def test_poster_overflow_rejected(self):
        doc={'slug':'overflow','title':'标题','scope':'测试','points':['工业协议\n'*1000],'references':['测试']}
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError): poster.render_poster_bundle(doc,Path(td),['1x1_card'])
            self.assertFalse(list(Path(td).glob('*.png')))
    def test_poster_three_specs(self):
        doc={'slug':'kafka','title':'Kafka 分区内有序','subtitle':'同 Key 的分区条件','scope':'Kafka 常规分区策略','points':['分区数量及分区器不变。','消费者需要保持业务处理顺序。'],'references':['Apache Kafka Documentation']}
        with tempfile.TemporaryDirectory() as td:
            mf=poster.render_poster_bundle(doc,Path(td))
            self.assertEqual(len(mf['outputs']),3)
            self.assertEqual(mf['points'],doc['points'])
            self.assertEqual(mf['subtitle'],doc['subtitle'])
    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'ffmpeg required')
    def test_media_verification(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'smoke.mp4'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=blue:size=320x180:rate=30:duration=1','-f','lavfi','-i','sine=frequency=440:duration=1','-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac',str(p)],check=True)
            self.assertEqual(quality.verify_video(p,320,180,30,1,True)['decode'],'passed')
            with self.assertRaises(ValueError): quality.verify_video(p,320,180,30,1,False)
