"""Real negative media fixtures, and native 25-second UHD episode encoding."""
import copy
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from runtime.cli import load,DEFAULT_ASSETS
from runtime.episode import render_episode
from runtime.inspection import inspect_episode
from runtime.engine_v10_1.v10_2_release_gate import probe_mp4_g05
from runtime.visual_verify import verify_decoded_frames,FRAME_BYTES,frame_reference
from PIL import Image
from runtime.branding import assert_neutral,background
from runtime.contracts import validate_handoff
from runtime.assets import AssetCatalog

ROOT=Path(__file__).resolve().parents[1]
FONT=os.environ.get("XIAOLENG_FONT_PATH")
TOOLS=bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
JOB=ROOT/"examples/modbus_fc03_draft.json"

class TestBranding(unittest.TestCase):
    def test_brand_variants(self):
        for bad in ("小 冷", "ＸｉａｏＬｅｎｇ", "小-课堂", "关注我"):
            with self.assertRaises(ValueError):assert_neutral({"title":bad})
        assert_neutral("Modbus FC03 / Siemens PLC")
        job=load(JOB)
        job["knowledge"]["title"]="小冷 Modbus"
        with self.assertRaises(ValueError):
            validate_handoff(job["knowledge"],job["assets"],job["storyboard"],job["timeline"],AssetCatalog(DEFAULT_ASSETS))
    def test_neutral_background(self):
        im=background(None,(1920,1080),"enterprise")
        self.assertEqual(im.size,(1920,1080))
        self.assertEqual(im.getpixel((1,1)),(10,18,34))

@unittest.skipUnless(TOOLS,"FFmpeg and FFprobe required")
class TestMediaInjection(unittest.TestCase):
    def test_bad_media(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            def make(name,color,seconds=1):
                p=root/name
                subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i",f"color=c={color}:s=320x180:r=30:d={seconds}","-c:v","libx264","-threads","2","-pix_fmt","yuv420p","-movflags","+faststart",str(p)],check=True,timeout=30)
                return p
            valid=make("good.mp4","blue")
            black=make("black.mp4","black")
            wrong=make("short.mp4","blue",.3)
            corrupt=root/"broken.mp4";corrupt.write_bytes(b"invalid MP4 data")
            truncated=root/"truncated.mp4";truncated.write_bytes(valid.read_bytes()[:len(valid.read_bytes())//2])
            spec={"width":320,"height":180,"fps":30,"duration_s":1,"has_audio":False}
            self.assertEqual(probe_mp4_g05(str(valid),**spec)["status"],"PASS")
            for p in (black,wrong,corrupt,truncated):
                with self.subTest(p=p.name):self.assertEqual(probe_mp4_g05(str(p),**spec)["status"],"FAIL")
            self.assertEqual(probe_mp4_g05(str(valid),**{**spec,"width":640})["status"],"FAIL")
            self.assertEqual(probe_mp4_g05(str(valid),**{**spec,"has_audio":True})["status"],"FAIL")
            reference=root/"wrong.rgb";reference.write_bytes(bytes([255])*(30*FRAME_BYTES))
            with self.assertRaisesRegex(ValueError,"decoded visual mismatch"):
                verify_decoded_frames(valid,reference,30)
            red=make("red.mp4","red")
            equal_luma_green=Image.new("RGB",(96,54),(0,130,0))
            reference.write_bytes(frame_reference(equal_luma_green)*30)
            with self.assertRaisesRegex(ValueError,"decoded visual mismatch"):
                verify_decoded_frames(red,reference,30)
            # Localized corruption was below all previous aggregate thresholds.
            reference.write_bytes(bytes(FRAME_BYTES)*30)
            self.assertEqual(verify_decoded_frames(black,reference,30)["status"],"PASS")
            local=Image.new("RGB",(96,54),"black")
            local.paste((255,255,255),(16,12,24,18))
            from runtime.visual_verify import compare_frame, MAX_MEAN, MAX_SUBTITLE_MEAN, MAX_LARGE_ERROR_RATIO
            errors=compare_frame(frame_reference(local),bytes(FRAME_BYTES))
            self.assertLess(errors[0],MAX_MEAN)
            self.assertLess(errors[1],MAX_SUBTITLE_MEAN)
            self.assertLess(errors[2],MAX_LARGE_ERROR_RATIO)
            reference.write_bytes(frame_reference(local)*30)
            with self.assertRaisesRegex(ValueError,"decoded visual mismatch"):
                verify_decoded_frames(black,reference,30)
            reference.write_bytes(bytes(29*FRAME_BYTES))
            with self.assertRaisesRegex(ValueError,"decoded frame count"):
                verify_decoded_frames(valid,reference,29)

@unittest.skipUnless(TOOLS and FONT and Path(FONT).is_file(),"explicit native media environment required")
class TestNativeEpisodes(unittest.TestCase):
    def _run_native(self,width,height):
        job=load(JOB)
        job["assets"]["canvas"]={"width":width,"height":height,"fps":30}
        with tempfile.TemporaryDirectory() as td:
            output=Path(td)/"episode"
            report=render_episode(job,output,DEFAULT_ASSETS,font_path=FONT,timeout_s=900)
            self.assertEqual(report["frames"],750)
            self.assertEqual(report["canvas"],{"width":width,"height":height})
            self.assertEqual(report["geometry_evidence"]["frames_checked"],750)
            self.assertEqual(report["visual_evidence"]["frames_compared"],750)
            self.assertEqual(report["branding_evidence"]["background"],"neutral_generated")
            self.assertFalse(report["release_eligible"])
            verified=inspect_episode(output,report,timeout_s=300)
            self.assertEqual(verified["decoded_frames"],750)
            self.assertEqual(verified["gates"]["G05"]["status"],"PASS")
            # Retain only explicitly requested, successfully verified test outputs.
            # Ordinary local tests remain temporary and production code is unchanged.
            evidence_root=os.environ.get("XIAOLENG_NATIVE_EVIDENCE_DIR")
            if evidence_root:
                destination=Path(evidence_root)/f"{width}x{height}"
                destination.parent.mkdir(parents=True,exist_ok=True)
                shutil.copytree(output,destination)
                (destination/"inspection.json").write_text(
                    json.dumps(verified,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

    def test_1440p_full_episode(self):self._run_native(2560,1440)
    def test_4k_full_episode(self):self._run_native(3840,2160)


    def test_golden_release_drafts(self):
        cases = [
            ("modbus_fc03_channel.json", "channel", "mascot_01", "registered"),
            ("emqx_telegraf_kafka_enterprise.json", "enterprise", None, "neutral_generated"),
        ]
        for name, mode, mascot, background_source in cases:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as tmp:
                job = load(ROOT / "examples" / name)
                output = Path(tmp) / "episode"
                draft = render_episode(job, output, DEFAULT_ASSETS, font_path=FONT)
                checked = inspect_episode(output, draft)
                self.assertEqual(draft["mode"], mode)
                self.assertEqual(draft["branding_evidence"]["channel_mascot"], mascot)
                self.assertEqual(draft["branding_evidence"]["background"], background_source)
                self.assertEqual(draft["geometry_evidence"]["frames_checked"], draft["frames"])
                self.assertEqual(checked["decoded_frames"], draft["frames"])
                self.assertEqual(checked["gates"]["G03"]["status"], "PASS")
                self.assertEqual(checked["gates"]["G05"]["status"], "PASS")
                self.assertFalse(checked["release_eligible"])
