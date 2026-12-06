"""End-to-end negative release tests with real media, files and signatures.
Fixtures intentionally do not represent human approval or authorized narration.
"""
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
from runtime.review_bundle import verify_release_packet
from runtime.release import digest,GATES
from runtime.engine_v10_1.v10_2_release_gate import WEIGHTS

ROOT=Path(__file__).resolve().parents[1]
FONT=os.environ.get("XIAOLENG_FONT_PATH")
READY=bool(FONT and Path(FONT).is_file() and all(shutil.which(x) for x in ("ffmpeg","ffprobe","openssl")))

@unittest.skipUnless(READY,"explicit media and OpenSSL environment required")
class TestReleaseE2E(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root=Path(cls.temp.name)
        cls.episode=cls.root/"episode"
        job=load(ROOT/"examples/modbus_fc03_draft.json")
        # Real encoded silent episode: even a signed fixture claiming PASS must remain blocked.
        cls.manifest=render_episode(job,cls.episode,DEFAULT_ASSETS,font_path=FONT)
        cls.evidence=cls.root/"evidence";cls.evidence.mkdir()
        cls.proof=cls.evidence/"fixture.txt"
        cls.proof.write_text("TEST FIXTURE ONLY. No speech authorization or actual human acceptance.",encoding="utf-8")
        cls.private=cls.root/"private.pem";cls.public=cls.root/"public.pem"
        cls.other_private=cls.root/"other-private.pem";cls.other_public=cls.root/"other-public.pem"
        for private,public in ((cls.private,cls.public),(cls.other_private,cls.other_public)):
            cls.openssl("genpkey","-algorithm","ED25519","-out",private)
            cls.openssl("pkey","-in",private,"-pubout","-out",public)
        cls.original={"schema_version":"1.0","manifest_sha256":digest(cls.episode/"manifest.json"),
                      "voice_authorized":False,"voice_authorization_evidence":"fixture.txt",
                      "evidence":{"fixture.txt":digest(cls.proof)},
                      "review":{"schema_version":"1.0","hashes":cls.manifest["hashes"],
                                "gates":{g:{"status":"PASS","evidence":"fixture.txt"} for g in GATES},
                                "criteria":{k:{"score":100,"evidence":"fixture.txt"} for k in WEIGHTS},
                                "reviewer":"TEST FIXTURE","review_date":"2020-01-01","technical_sources":"fixture.txt",
                                "speech_alignment_evidence":"fixture.txt"}}
    @staticmethod
    def openssl(*args):
        subprocess.run(["openssl",*map(str,args)],check=True,capture_output=True,timeout=15)
    def setUp(self):
        self.packet=copy.deepcopy(self.original)
        self.packet_path=self.root/"packet.json"
        self.signature=self.root/"packet.sig"
    def sign(self):
        self.packet_path.write_text(json.dumps(self.packet,sort_keys=True),encoding="utf-8")
        self.openssl("pkeyutl","-sign","-inkey",self.private,"-rawin","-in",self.packet_path,"-out",self.signature)
    def verify(self,public=None):
        return verify_release_packet(self.episode,self.packet_path,self.signature,public or self.public,self.evidence)
    def mutate_file(self,path,data):
        original=path.read_bytes()
        self.addCleanup(path.write_bytes,original)
        path.write_bytes(data)
    def test_silent_signed_all_pass_stays_blocked(self):
        self.sign()
        result=self.verify()
        self.assertEqual(result["status"],"blocked")
        self.assertIn("authorized narration missing",result["blockers"])
        self.assertTrue(any("G08" in x for x in result["blockers"]))
        self.assertFalse(result["release_eligible"])
        self.assertTrue(result["publication_requires_explicit_operator_approval"])
        self.assertEqual(result["automatic"]["decoded_frames"],750)
        self.assertEqual(result["automatic"]["gates"]["G05"]["status"],"PASS")
        self.packet["voice_authorized"]=True
        self.sign()
        self.assertIn("authorized narration missing",self.verify()["blockers"])
    def test_missing_human_gate_blocks(self):
        self.packet["review"]["gates"]["G10"]["status"]="NOT_RUN"
        self.sign()
        self.assertIn("G10: human evidence incomplete",self.verify()["blockers"])
    def test_wrong_reviewer_key_and_signature_tamper(self):
        self.sign()
        with self.assertRaisesRegex(ValueError,"signature verification failed"):
            self.verify(self.other_public)
        self.packet_path.write_bytes(self.packet_path.read_bytes()+b" ")
        with self.assertRaisesRegex(ValueError,"signature verification failed"):
            self.verify()
    def test_manifest_tamper(self):
        self.sign()
        path=self.episode/"manifest.json"
        self.mutate_file(path,path.read_bytes()+b" ")
        with self.assertRaisesRegex(ValueError,"manifest hash mismatch"):
            self.verify()
    def test_artifact_tamper(self):
        self.sign()
        path=self.episode/self.manifest["artifacts"]["display_srt"]
        self.mutate_file(path,path.read_bytes()+b"changed")
        with self.assertRaisesRegex(ValueError,"artifact hash mismatch"):
            self.verify()
    def test_signed_wrong_artifact_hash(self):
        self.packet["review"]["hashes"]["mp4"]="0"*64
        self.sign()
        with self.assertRaisesRegex(ValueError,"signed review/artifact hash mismatch"):
            self.verify()
    def test_missing_evidence_and_path_escape(self):
        self.sign()
        original=self.proof.read_bytes()
        self.proof.unlink()
        try:
            with self.assertRaisesRegex(ValueError,"missing/unsafe artifact"):
                self.verify()
        finally:
            self.proof.write_bytes(original)
        self.packet["review"]["gates"]["G01"]["evidence"]="../fixture.txt"
        self.packet["evidence"]["../fixture.txt"]=digest(self.proof)
        self.sign()
        with self.assertRaisesRegex(ValueError,"invalid artifact filename"):
            self.verify()
    def test_evidence_tamper(self):
        self.sign()
        self.mutate_file(self.proof,b"tampered evidence")
        with self.assertRaisesRegex(ValueError,"evidence file hash mismatch"):
            self.verify()
