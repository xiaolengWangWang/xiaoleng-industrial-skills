"""Evidence-bound G01–G11 review; no automatic claim of human acceptance."""
import hashlib
from pathlib import Path
from .engine_v10_1.v10_2_release_gate import compute_weighted_score,WEIGHTS

GATES={f"G{i:02d}" for i in range(1,12)}
STATES={"PASS","FAIL","NOT_RUN","NOT_APPLICABLE"}

def digest(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda:f.read(1048576),b""):
            h.update(block)
    return h.hexdigest()

def evaluate_review(artifacts,review,automatic):
    """Check internal evidence consistency. Signed acceptance uses review_bundle."""
    if set(artifacts)!={"mp4","display_srt","tts_srt"}:
        raise ValueError("all three artifacts required")
    hashes={name:digest(path) for name,path in artifacts.items()}
    if review.get("hashes")!=hashes:
        raise ValueError("review/artifact hash mismatch")
    if automatic.get("hashes")!=hashes:
        raise ValueError("automatic evidence/artifact hash mismatch")
    gates=review.get("gates",{})
    if set(gates)!=GATES:
        raise ValueError("exact G01–G11 required")
    for name,item in gates.items():
        if not isinstance(item,dict) or item.get("status") not in STATES:
            raise ValueError(f"invalid gate: {name}")
        if item["status"] in ("PASS","NOT_APPLICABLE") and (not isinstance(item.get("evidence"),str) or not item["evidence"].strip()):
            raise ValueError(f"missing gate evidence: {name}")
    criteria=review.get("criteria",{})
    if set(criteria)!=set(WEIGHTS):
        raise ValueError("all score criteria required")
    if any(not isinstance(v.get("evidence"),str) or not v["evidence"].strip() for v in criteria.values()):
        raise ValueError("score evidence required")
    score=compute_weighted_score({k:v.get("score") for k,v in criteria.items()})
    signed=all(isinstance(review.get(k),str) and review[k].strip() for k in ("reviewer","review_date","technical_sources","speech_alignment_evidence"))
    required={"G01","G02","G03","G04","G05","G06","G07","G08","G09","G10","G11"}
    evidence=automatic.get("gates",{})
    verified=all(isinstance(evidence.get(k),dict) and evidence[k].get("status")=="PASS" and isinstance(evidence[k].get("evidence"),str) and evidence[k]["evidence"].strip() for k in required)
    consistent=bool(signed and verified and all(gates[k]["status"]=="PASS" for k in GATES)
                  and automatic.get("delivery_mode")=="muxed_audio" and automatic.get("voice_authorized") is True)
    return {"hashes": hashes, "manual_score": score, "release_eligible": False, "full_marks": False,
            "status": "evidence_consistent" if consistent else "pending_or_failed"}
