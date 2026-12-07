import datetime
from contextlib import redirect_stdout
from io import StringIO
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from runtime.cli import main
from runtime.review_bundle import verify_signature,verify_attachments
from runtime.release import digest,GATES
from runtime.engine_v10_1.v10_2_release_gate import WEIGHTS

class TestReviewBundle(unittest.TestCase):
    def test_review_cli_reports_blocked_status_and_keeps_legacy_alias(self):
        args = ["episode", "--packet", "packet.json", "--signature", "packet.sig",
                "--reviewer-key", "key.pem", "--evidence-dir", "evidence"]
        report = {"status": "blocked", "release_eligible": False}
        with patch("runtime.review_bundle.verify_release_packet", return_value=report) as verify:
            with patch("sys.argv", ["cli", "review", *args]), redirect_stdout(StringIO()) as output:
                with self.assertRaises(SystemExit) as exit_status:
                    main()
                self.assertEqual(exit_status.exception.code, 1)
                self.assertEqual(json.loads(output.getvalue()), report)
            with patch("sys.argv", ["cli", "review-packet", *args]), redirect_stdout(StringIO()) as output:
                main()
                self.assertEqual(json.loads(output.getvalue()), report)
            self.assertEqual(verify.call_count, 2)
            verify.return_value = {"status": "review_packet_complete", "release_eligible": False}
            with patch("sys.argv", ["cli", "review", *args]), redirect_stdout(StringIO()) as output:
                main()
                self.assertEqual(json.loads(output.getvalue()), verify.return_value)

    def test_attachment_hash_binding(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); proof=root/"proof.txt";proof.write_text("fixture only")
            review={"schema_version":"1.0","hashes":{k:"0"*64 for k in ("mp4","display_srt","tts_srt")},
                    "gates":{k:{"status":"PASS","evidence":"proof.txt"} for k in GATES},
                    "criteria":{k:{"score":100,"evidence":"proof.txt"} for k in WEIGHTS},
                    "reviewer":"Test Fixture","review_date":"2020-01-01","technical_sources":"proof.txt","speech_alignment_evidence":"proof.txt"}
            packet={"review":review,"evidence":{"proof.txt":digest(proof)},"voice_authorization_evidence":"proof.txt"}
            self.assertEqual(verify_attachments(packet,root),review)
            proof.write_text("tampered")
            with self.assertRaisesRegex(ValueError,"hash mismatch"):verify_attachments(packet,root)
    @unittest.skipUnless(shutil.which("openssl"),"OpenSSL required")
    def test_real_ed25519_signature(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            private,public,packet,signature=[root/n for n in ("private.pem","public.pem","packet.json","packet.sig")]
            packet.write_text('{"fixture":true}')
            def run(*args):subprocess.run(["openssl",*map(str,args)],check=True,capture_output=True,timeout=15)
            run("genpkey","-algorithm","ED25519","-out",private)
            run("pkey","-in",private,"-pubout","-out",public)
            run("pkeyutl","-sign","-inkey",private,"-rawin","-in",packet,"-out",signature)
            self.assertEqual(verify_signature(packet,signature,public),digest(public))
            packet.write_text('{"fixture":false}')
            with self.assertRaisesRegex(ValueError,"signature verification failed"):verify_signature(packet,signature,public)
