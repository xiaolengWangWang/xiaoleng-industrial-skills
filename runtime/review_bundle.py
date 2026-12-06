"""Offline release evidence packet verification. Verification never publishes artifacts."""
import datetime
import json
import re
import subprocess
from pathlib import Path
from .contracts import validate
from .inspection import inspect_episode,_safe
from .release import digest,GATES
from .engine_v10_1.v10_2_release_gate import compute_weighted_score
from .audio import _measure

def _load(path,max_bytes=2*1024*1024):
    if path.is_symlink() or not path.is_file() or path.stat().st_size>max_bytes:
        raise ValueError("invalid evidence JSON")
    def unique(items):
        result={}
        for k,v in items:
            if k in result:raise ValueError("duplicate evidence key")
            result[k]=v
        return result
    return json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=unique)

def verify_signature(packet_path,signature_path,public_key):
    packet_path,signature_path,public_key=map(Path,(packet_path,signature_path,public_key))
    for p,limit in ((packet_path,2*1024*1024),(signature_path,4096),(public_key,16384)):
        if p.is_symlink() or not p.is_file() or not 0<p.stat().st_size<=limit:
            raise ValueError("invalid signature input")
    try:
        subprocess.run(["openssl","pkeyutl","-verify","-pubin","-inkey",str(public_key),
                        "-rawin","-in",str(packet_path),"-sigfile",str(signature_path)],
                       check=True,capture_output=True,timeout=15)
    except (subprocess.CalledProcessError,subprocess.TimeoutExpired,OSError) as exc:
        raise ValueError("review signature verification failed") from exc
    return digest(public_key)

def verify_attachments(packet,evidence_root):
    """Every claim refers to a real local file whose digest is signed with the review."""
    evidence_root=Path(evidence_root).resolve(strict=True)
    review=validate("review",packet["review"])
    attachments=packet["evidence"]
    if not isinstance(attachments,dict) or not 1<=len(attachments)<=64:
        raise ValueError("invalid evidence index")
    refs={item["evidence"] for item in review["gates"].values() if item["evidence"]}
    refs.update(item["evidence"] for item in review["criteria"].values())
    refs.update((review["technical_sources"],review["speech_alignment_evidence"],packet["voice_authorization_evidence"]))
    if set(attachments)!=refs:
        raise ValueError("evidence reference/index mismatch")
    for name,sha in attachments.items():
        if not isinstance(sha,str) or not re.fullmatch("[0-9a-f]{64}",sha):
            raise ValueError("invalid evidence digest")
        path=_safe(evidence_root,name)
        if not 0<path.stat().st_size<=256*1024*1024 or digest(path)!=sha:
            raise ValueError(f"evidence file hash mismatch: {name}")
    date=datetime.date.fromisoformat(review["review_date"])
    if date>datetime.datetime.now(datetime.timezone.utc).date():
        raise ValueError("review date in future")
    return review

def verify_release_packet(episode_root,packet_path,signature_path,public_key,evidence_root):
    """A configured operator key authenticates reviewer assertions, not their factual truth."""
    root=Path(episode_root).resolve(strict=True)
    packet_path=Path(packet_path)
    key_sha=verify_signature(packet_path,signature_path,public_key)
    packet=_load(packet_path)
    required={"schema_version","manifest_sha256","review","evidence","voice_authorized","voice_authorization_evidence"}
    if set(packet)!=required or packet["schema_version"]!="1.0" or type(packet["voice_authorized"]) is not bool:
        raise ValueError("invalid release packet")
    manifest_path=_safe(root,"manifest.json")
    if digest(manifest_path)!=packet["manifest_sha256"]:
        raise ValueError("signed packet/manifest hash mismatch")
    manifest=_load(manifest_path)
    review=verify_attachments(packet,evidence_root)
    automatic=inspect_episode(root,manifest)
    if review["hashes"]!=automatic["hashes"]:
        raise ValueError("signed review/artifact hash mismatch")
    blockers=[]
    for gate in sorted(GATES):
        if review["gates"][gate]["status"]!="PASS":blockers.append(gate+": human evidence incomplete")
        if automatic["gates"][gate]["status"]=="FAIL":blockers.append(gate+": automatic check failed")
    for gate in ("G03","G05"):
        if automatic["gates"][gate]["status"]!="PASS":blockers.append(gate+": independent check incomplete")
    if manifest["delivery_mode"]!="muxed_audio" or not packet["voice_authorized"]:
        blockers.append("authorized narration missing")
    else:
        mp4=_safe(root,manifest["artifacts"]["mp4"])
        try:
            measurement=_measure(mp4,180,-16)
            if abs(measurement["input_i"]+16)>1 or measurement["input_tp"]>-1:
                blockers.append("final audio outside -16 LUFS / -1 dBTP profile")
        except (ValueError,subprocess.SubprocessError,OSError):
            blockers.append("final audio measurement failed")
    if manifest.get("canvas")!={"width":3840,"height":2160}:
        blockers.append("G08: this full-quality review requires native 4K evidence")
    scores={k:v["score"] for k,v in review["criteria"].items()}
    score=compute_weighted_score(scores)
    # This entry point verifies package completeness only. No automated publishing authority.
    return {"status":"review_packet_complete" if not blockers else "blocked",
            "blockers":blockers,"manual_score":score,"all_scores_100":all(v==100 for v in scores.values()),
            "manifest_sha256":packet["manifest_sha256"],"review_packet_sha256":digest(packet_path),
            "reviewer_key_sha256":key_sha,"reviewer":review["reviewer"],"evidence_count":len(packet["evidence"]),
            "automatic":automatic,"release_eligible":False,"publication_requires_explicit_operator_approval":True,
            "note":"Signed reviewer claims remain human evidence; signature does not prove technical or speech correctness."}
