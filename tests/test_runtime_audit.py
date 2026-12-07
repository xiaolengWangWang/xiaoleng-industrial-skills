import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from subprocess import CompletedProcess

from runtime.engine_v10_1 import v10_1_tts as tts
from runtime.engine_v10_1 import v10_2_srt_writer as srt
from runtime.engine_v10_1 import v10_2_release_gate as gate


class TestRuntimeAudit(unittest.TestCase):
    def test_tts_preserves_multidigit_numbers(self):
        for value in ('12字节', '32字节', '102字节', '1.2字节'):
            self.assertEqual(tts.compile_tts_text(value), value)
        self.assertEqual(tts.compile_tts_text('2字节'), '两字节')
        self.assertEqual(tts.compile_tts_text('通过Modbus读取'), '通过莫德巴斯读取')
        self.assertEqual(tts.compile_tts_text('ModbusX'), 'ModbusX')

    def test_hex_chinese_boundaries(self):
        self.assertEqual(tts.compile_tts_text('报文01 03 00 00 00 02结束'), '报文零一、零三、零零、零零、零零、零二结束')

    def test_timeline_continuous(self):
        shots, duration = tts.build_synchronized_timeline([['第一句'], ['第二句']])
        self.assertEqual(shots[0].end_s, shots[1].start_s)
        self.assertAlmostEqual(duration, shots[-1].cues[-1][1]+.5)
        for kwargs in ({'gap_s': -1}, {'tail_s': math.nan}, {'cover_s': -1}):
            with self.assertRaises(ValueError):
                tts.build_synchronized_timeline([['第一句']], **kwargs)

    def test_wrap(self):
        with self.assertRaises(ValueError):
            srt.balance_two_lines('A'*60)
        with self.assertRaises(ValueError):
            srt.balance_two_lines('字'*49)
        self.assertLessEqual(len(srt.balance_two_lines('第一行\n第二行\n第三行').splitlines()), 2)
        result = srt.balance_two_lines('设备通过 MQTT over TLS 连接网关', 18)
        self.assertIn('MQTT over TLS', result)
        self.assertTrue(all(len(x)<=18 for x in result.splitlines()))

    def test_invalid_srt(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for start, end in [(-.1, 1), (2, 1), (1, 1), (1, 4), (math.nan, 1), (1, 1.0001)]:
                shot = tts.ShotTiming(1, 0, 3, [(start, end, '字', '字')])
                with self.assertRaises(ValueError):
                    srt.export_dual_srt([shot], td, 'test', duration_s=3)
            self.assertEqual(list(root.iterdir()), [])
            shot = tts.ShotTiming(1, 0, 3, [(1, 2, '字', '字')])
            with self.assertRaises(ValueError):
                srt.export_dual_srt([shot], td, '../test', duration_s=3)
            d, t = srt.export_dual_srt([shot], td, 'test', duration_s=3)
            self.assertEqual(Path(d).read_text(), Path(t).read_text())
            with self.assertRaises(FileExistsError):
                srt.export_dual_srt([shot], td, 'test', duration_s=3)

    def test_scores(self):
        scores = dict.fromkeys(gate.WEIGHTS, 100)
        self.assertEqual(gate.compute_weighted_score(scores), 100)
        for value in (120, -1, math.nan, math.inf, True, '100'):
            with self.assertRaises(ValueError):
                gate.compute_weighted_score({**scores, 'audio': value})

    def test_g05_fail_closed(self):
        meta = {'streams': [{'codec_type':'video','codec_name':'h264','pix_fmt':'yuv420p','width':1920,'height':1080,'avg_frame_rate':'30/1','duration':'2','index':0}], 'format':{'format_name':'mov,mp4'}}
        spec = dict(width=1920,height=1080,fps=30,duration_s=2,has_audio=False)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)/'fixture.mp4'
            path.write_bytes(b'fixture')
            for code, log, expected in [(1,'decode error','FAIL'), (0,'black_start:0','FAIL'), (0,'','PASS')]:
                with patch.object(gate.subprocess, 'run', side_effect=[CompletedProcess([],0,json.dumps(meta),''), CompletedProcess([],code,'',log)]):
                    self.assertEqual(gate.probe_mp4_g05(str(path), **spec)['status'], expected)
            with patch.object(gate.subprocess, 'run', side_effect=FileNotFoundError):
                self.assertEqual(gate.probe_mp4_g05(str(path), **spec)['status'], 'FAIL')
