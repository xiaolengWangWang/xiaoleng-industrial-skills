import tempfile, unittest, shutil, wave
from pathlib import Path
from PIL import Image, ImageDraw
from test_engine_v10 import v10, audio, _write_test_wav
import v10_subtitle as sub
import v10_release as release

class TestUpgradeV1004(unittest.TestCase):
    def test_default_fps_and_cover(self):
        self.assertEqual(v10.FPS,30); self.assertEqual(v10.COVER_SEC,.9)
    def test_technical_terms_protected(self):
        text='串行 Modbus 由主站按站号轮询，从站响应，若未应答则等待超时，再轮询下一站。'
        tokens=sub.tokenize_caption(text)
        self.assertEqual(''.join(t[0] for t in tokens),text)
        self.assertIn('响应',[t[0] for t in tokens])
        self.assertIn('下一站',[t[0] for t in tokens])
        draw=ImageDraw.Draw(Image.new('RGB',(16,16)))
        lay=sub.layout_karaoke_subtitle(draw,text,v10.get_font)
        self.assertTrue(lay['fits_box'])
        self.assertFalse(any(''.join(t[0] for t in line).rstrip().endswith('响') for line,_ in lay['lines']))
    def test_mascot_bounds(self):
        from unittest.mock import patch
        frame=Image.new('RGB',(1920,1080))
        calls=[]; original=Image.Image.paste
        def spy(im,src,box=None,mask=None):
            if im is frame and isinstance(src,Image.Image): calls.append((box,src.size))
            return original(im,src,box,mask)
        with patch.object(Image.Image,'paste',spy):
            for x,y in [(-500,-500),(2400,950),(50,800)]:
                v10.draw_grounded_mascot(frame,'mascot_04.png',610,x,y,.4)
        self.assertEqual(len(calls),3)
        for (x,y),(w,h) in calls:
            self.assertGreaterEqual(x,24); self.assertGreaterEqual(y,90)
            self.assertLessEqual(x+w,1896); self.assertLessEqual(y+h,860)
    @unittest.skipUnless(shutil.which('ffmpeg'),'FFmpeg required')
    def test_two_pass_loudness_and_sample_count(self):
        with tempfile.TemporaryDirectory() as td:
            src=Path(td)/'input.wav'; dst=Path(td)/'out.wav'
            import subprocess
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=f=440:r=48000:d=3','-af','volume=0.2','-c:a','pcm_s16le',str(src)],check=True)
            with self.assertRaises(ValueError): audio.verify_loudness(src)
            audio.normalize_voice(src,dst)
            self.assertEqual(audio.verify_loudness(dst)['status'],'passed')
            with wave.open(str(src)) as a,wave.open(str(dst)) as b: self.assertEqual(a.getnframes(),b.getnframes())
    def test_full_marks_blocked_without_evidence(self):
        h={'video_sha256':'a','srt_sha256':'b'}
        r={**h,'reviewer':'fixture','review_date':'fixture','technical_sources':'fixture','speech_alignment_evidence':'fixture','criteria':{k:{'score':100,'evidence':'fixture'} for k in release.RUBRIC}}
        checks={k:'passed' for k in ('encoding_decode_black','srt_timeline','voice_audio_signal','publication_loudness')}
        self.assertFalse(release.grade(checks,h,r)['full_marks'])
