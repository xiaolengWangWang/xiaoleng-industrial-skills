"""Actual rendering/encoding smoke checks (not formal delivery acceptance)."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from runtime.video import VideoRenderer
from runtime.poster import render_poster,export_svg
from runtime.audio import mux_audio

ROOT=Path(__file__).resolve().parents[1]
FONT=os.environ.get("XIAOLENG_FONT_PATH")
ASSETS=ROOT/"xiaoleng-industrial-assets"/"assets"

@unittest.skipUnless(FONT and Path(FONT).is_file() and shutil.which("ffmpeg") and shutil.which("ffprobe"),"explicit media test environment required")
class TestRealMedia(unittest.TestCase):
    def test_poster_and_video_mux(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            nodes=[{"asset_id":ident,"display_name":label,"state":"comm"} for ident,label in [("plc","PLC"),("gateway","Gateway"),("hmi","HMI"),("vfd","VFD"),("switch","Switch")]]
            knowledge={"title":"Modbus FC03","subtitle":"Engineering reference","version":"V1.1b3","scope":"示意","references":["modbus.org"],"points":["CRC check","事务号","Read only"]}
            for spec,size in (("16x9_4k",(3840,2160)),("9x16_4k",(2160,3840)),("1x1_card",(2160,2160))):
                path=root/f"{spec}.png"
                result=render_poster(ASSETS,path,knowledge,nodes,font_path=FONT,spec=spec)
                self.assertEqual(result["points_rendered"],3)
                with Image.open(path) as im:self.assertEqual(im.size,size)
            export_svg(root/"diagram.svg","FC03",nodes,"RTU")
            renderer=VideoRenderer(ASSETS,font_path=FONT)
            path=root/"silent.mp4"
            renderer.render_clip(path,2,title="Modbus FC03",episode_tag="",nodes=nodes,subtitle="Modbus FC03 读取",packet_label="01 03",mode="enterprise")
            voice=root/"fixture.wav"
            subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","sine=frequency=440:sample_rate=48000:duration=2","-c:a","pcm_s16le",str(voice)],check=True,timeout=30)
            result=mux_audio(path,voice,root/"mux.mp4")
            self.assertEqual(result["g05"]["status"],"PASS")
            self.assertLessEqual(abs(result["integrated_lufs"]+16),1)
            self.assertEqual(result["word_alignment"],"NOT_RUN")
