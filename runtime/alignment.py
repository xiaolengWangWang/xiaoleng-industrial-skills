"""Validate externally measured word timestamps; never infer speech from synthetic audio."""
import math
import re
from .release import digest

def validate_word_alignment(wav_path,expected_text,measurement,*,cue_seconds):
    """Checks binding, coverage and monotone timestamps, not recognizer correctness."""
    if not isinstance(measurement,dict) or measurement.get("sha256")!=digest(wav_path):
        raise ValueError("word evidence not bound to cue WAV")
    if not isinstance(measurement.get("method"),str) or not measurement["method"].strip():
        raise ValueError("alignment method required")
    if type(cue_seconds) not in (int,float) or not math.isfinite(cue_seconds) or not 0<cue_seconds<=120:
        raise ValueError("invalid cue duration")
    words=measurement.get("words")
    if not isinstance(words,list) or not 1<=len(words)<=4096:
        raise ValueError("missing word timestamps")
    actual=[]; prev=0
    for item in words:
        if not isinstance(item,dict) or not isinstance(item.get("text"),str) or not item["text"].strip():
            raise ValueError("invalid word")
        start,end=item.get("start_s"),item.get("end_s")
        if any(type(x) not in (int,float) or not math.isfinite(x) for x in (start,end)) or not prev<=start<end<=cue_seconds:
            raise ValueError("invalid/overlapping/out-of-range word timestamp")
        actual.append(item["text"]);prev=end
    normalize=lambda text:re.sub(r"\s+","",text)
    if normalize("".join(actual))!=normalize(expected_text):
        raise ValueError("aligned transcript does not match TTS")
    return {"status":"STRUCTURE_VALID","words":len(words),"sha256":measurement["sha256"],
            "method":measurement["method"],"speech_correctness":"NOT_RUN","voice_authorized":False}
