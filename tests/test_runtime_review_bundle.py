import datetime
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from runtime.review_bundle import verify_signature,verify_attachments
from runtime.release import digest,GATES
from runtime.engine_v10_1.v10_2_release_gate import WEIGHTS

class TestReviewBundle(unittest.TestCase):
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
