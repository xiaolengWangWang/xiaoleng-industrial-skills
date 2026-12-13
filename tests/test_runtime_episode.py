import math
import os
import shutil
import struct
import tempfile
import unittest
import wave
from pathlib import Path
from runtime.cli import load,DEFAULT_ASSETS
from runtime.narration import build_measured_job,assemble_cues,read_cue
from runtime.episode import render_episode,frame_schedule

ROOT=Path(__file__).resolve().parents[1]
FONT=os.environ.get("XIAOLENG_FONT_PATH")

def tone(path,n,amplitude=3000):
    block=struct.pack("<"+"h"*480,*[round(amplitude*math.sin(2*math.pi*i/48)) for i in range(480)])
    with wave.open(str(path),"wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(48000)
        f.writeframes((block*((n+479)//480))[:n*2])

class TestEpisode(unittest.TestCase):
    def test_exact_cue_samples(self):
        job=load(ROOT/"examples/modbus_fc03_draft.json")
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            paths=[root/f"cue{i}.wav" for i in range(3)]
            for path,n in zip(paths,(403200,432000,216000)):
                tone(path,n)
            measured=build_measured_job(job,paths)
            self.assertAlmostEqual(measured["timeline"]["duration_s"],25)
            info=assemble_cues(measured["timeline"],paths,root/"voice.wav")
            self.assertEqual(info["samples"],1200000)
            self.assertEqual(info["cues"][0]["start_sample"],28800)
            self.assertEqual(info["cues"][1]["start_sample"],480000)
            self.assertFalse(info["voice_authorized"])
            with wave.open(str(root/"voice.wav"),"rb") as f:
                self.assertEqual(f.getnframes(),1200000)
                self.assertEqual(f.readframes(28800),b"\x00\x00"*28800)
            tone(paths[0],400000)
            with self.assertRaises(ValueError):assemble_cues(measured["timeline"],paths,root/"bad.wav")
            self.assertFalse((root/"bad.wav").exists())
            tone(paths[0],4800,0)
            with self.assertRaises(ValueError):read_cue(paths[0])

    def test_frame_schedule(self):
        job=load(ROOT/"examples/modbus_fc03_draft.json")
        count,cover,intervals=frame_schedule(job["timeline"],30)
        self.assertEqual((count,cover,intervals),(750,15,[(18,270),(300,570),(600,735)]))

    @unittest.skipUnless(FONT and Path(FONT).is_file() and shutil.which("ffmpeg") and shutil.which("ffprobe"),"media environment required")
    def test_full_episode(self):
        job=load(ROOT/"examples/modbus_fc03_draft.json")
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            paths=[root/f"cue{i}.wav" for i in range(3)]
            for path,n in zip(paths,(403200,432000,216000)):tone(path,n)
            report=render_episode(job,root/"episode",DEFAULT_ASSETS,font_path=FONT,wavs=paths)
            self.assertEqual(report["frames"],750)
            self.assertEqual(report["delivery_mode"],"muxed_audio")
            self.assertFalse(report["release_eligible"])
            self.assertEqual(report["gates"]["G05"],"PASS")
            self.assertEqual(report["word_alignment"],"NOT_RUN")
            self.assertTrue((root/"episode/episode.mp4").is_file())
            self.assertEqual(report["geometry_evidence"]["frames_checked"],750)
            from runtime.inspection import inspect_episode
            verified=inspect_episode(root/"episode",report)
            self.assertEqual(verified["decoded_frames"],750)
            self.assertEqual(verified["visual_evidence"]["frames_compared"],750)
            self.assertEqual(verified["visual_evidence"]["status"],"PASS")
            from zipfile import ZipFile
            folder = root/"episode"
            display = (folder/report["artifacts"]["display_srt"]).read_bytes()
            self.assertEqual((folder/"episode.srt").read_bytes(), display)
            slug = job["knowledge"]["slug"]
            with ZipFile(folder/"delivery.zip") as bundle:
                self.assertIsNone(bundle.testzip())
                self.assertEqual(bundle.read(slug+".srt"), display)
                self.assertIn(slug+".mp4", bundle.namelist())
                self.assertNotIn("frames.rgb", bundle.namelist())
                for preset in ("16x9_4k", "9x16_4k", "1x1_card"):
                    self.assertIn("posters/"+preset+".png", bundle.namelist())
            (folder/"episode.srt").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "delivery hash mismatch"):
                inspect_episode(folder, report)
            (folder/"episode.srt").write_bytes(display)
            reference=root/"episode/frames.rgb"
            self.assertTrue(reference.is_file())
            with reference.open("r+b") as f:
                f.write(b"\xff"*15552)
            with self.assertRaisesRegex(ValueError,"visual reference hash mismatch"):
                inspect_episode(root/"episode",report)
            self.assertEqual(verified["gates"]["G03"]["status"],"PASS")
            self.assertEqual(verified["gates"]["G05"]["status"],"PASS")
            self.assertFalse(verified["release_eligible"])
