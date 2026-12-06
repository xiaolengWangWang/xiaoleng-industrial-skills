import copy, tempfile, unittest, subprocess, shutil
from pathlib import Path
from test_engine_v10 import v10,ref_mb,tmpl_mqtt
import reference_modbus_intro_v10 as intro
import v10_animation as anim
import v10_release as release
import v10_quality as quality

class TestReleaseV1003(unittest.TestCase):
    def test_all_polling_phases_sampled(self):
        sc=intro.EPISODES[0]['scenes'][1]; stations=sc['cfg']['stations']; dur=11
        observed={anim.polling_phase(stations,t,dur)[:2] for t in release.stage_samples(sc,dur)}
        expected={(i,p) for i,s in enumerate(stations) for p in ('request','wait',s['outcome'])}
        self.assertEqual(observed,expected)
    def test_legacy_card_overflow(self):
        eps=copy.deepcopy(ref_mb.EPISODES); sc=next(s for s in eps[0]['scenes'] if s['mode']=='three_cards'); c=list(sc['cfg']['cards'][0]); c[2]='测试'*300; sc['cfg']['cards'][0]=tuple(c)
        with self.assertRaises(ValueError): v10.audit_series('Modbus',eps)
    def test_outro_overflow(self):
        eps=copy.deepcopy(intro.EPISODES);eps[0]['next_preview']='测试'*300
        with self.assertRaises(ValueError): v10.audit_series('Modbus',eps)
    def test_srt_consistency_and_mismatch(self):
        cues,d=v10.build_cues(intro.EPISODES[0]['scenes'])
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'a.srt';v10.write_srt(cues,p);self.assertTrue(release.verify_srt(p,cues,d));p.write_text(p.read_text().replace(cues[0]['caption'],'错误'),encoding='utf-8')
            with self.assertRaises(ValueError): release.verify_srt(p,cues,d)
    def test_srt_overlap(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'a.srt';p.write_text('1\n00:00:00,600 --> 00:00:03,000\n一\n\n2\n00:00:02,000 --> 00:00:05,000\n二\n',encoding='utf-8')
            with self.assertRaises(ValueError): release.read_srt(p)
    def test_no_fake_grade(self):
        r=release.grade({'encoding_decode_black':'passed','srt_timeline':'passed','voice_audio_signal':'passed'},{'video_sha256':'a','srt_sha256':'b'})
        self.assertIsNone(r['manual_score']); self.assertFalse(r['full_marks'])
    def test_grade_bound_to_evidence(self):
        hashes={'video_sha256':'a','srt_sha256':'b'}; review={**hashes,'reviewer':'test fixture','review_date':'test','technical_sources':'test fixture','speech_alignment_evidence':'test fixture','criteria':{k:{'score':100,'evidence':'synthetic fixture'} for k in release.RUBRIC}}; checks={'encoding_decode_black':'passed','srt_timeline':'passed','voice_audio_signal':'passed'}
        self.assertFalse(release.grade(checks,hashes,review)['full_marks']); checks['voice_audio_signal']='failed';self.assertFalse(release.grade(checks,hashes,review)['full_marks'])
        with self.assertRaises(ValueError):release.grade(checks,{**hashes,'video_sha256':'different'},review)
    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'ffmpeg required')
    def test_black_segment_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'black.mp4';subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=black:s=320x180:r=30:d=1','-c:v','libx264','-pix_fmt','yuv420p',str(p)],check=True)
            with self.assertRaisesRegex(ValueError,'black segment'): quality.verify_video(p,320,180,30,1,False)
