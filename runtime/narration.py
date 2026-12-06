"""Bounded per-cue PCM assembly; sample counts are the timing source, not text estimates."""
import copy
import math
import os
import struct
import tempfile
import wave
from pathlib import Path
from .release import digest
from .engine_v10_1.v10_1_tts import compile_tts_text

RATE=48000
MAX_SAMPLES=120*RATE
MAX_BYTES=MAX_SAMPLES*2+65536

def read_cue(path):
    path=Path(path)
    if not path.is_file() or path.stat().st_size>MAX_BYTES:
        raise ValueError("missing or oversized cue WAV")
    with wave.open(str(path),"rb") as wav:
        if (wav.getnchannels(),wav.getsampwidth(),wav.getframerate(),wav.getcomptype())!=(1,2,RATE,"NONE"):
            raise ValueError("cue WAV must be mono PCM16 at 48000 Hz")
        count=wav.getnframes()
        if not 1<=count<=MAX_SAMPLES:
            raise ValueError("invalid cue sample count")
        data=wav.readframes(count)
        if len(data)!=count*2:
            raise ValueError("truncated cue WAV")
    peak=0
    energy=0
    for (sample,) in struct.iter_unpack("<h",data):
        peak=max(peak,abs(sample))
        energy+=sample*sample
    rms=math.sqrt(energy/count)
    if peak>=32767 or rms<16:
        raise ValueError("clipped or silent cue WAV")
    return data,{"samples":count,"seconds":count/RATE,"sha256":digest(path),"peak_pcm16":peak}

def _sample(seconds):
    if type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<=seconds<=120:
        raise ValueError("invalid timeline time")
    return round(seconds*RATE)

def build_measured_job(job,wavs,*,gap_s=None):
    """Recompute cue times from decoded samples; validate pacing separately before rendering."""
    result=copy.deepcopy(job)
    shots=result["storyboard"]["shots"]
    if len(wavs)!=len(shots):
        raise ValueError("exactly one WAV per shot required")
    mode=result["assets"]["mode"]
    gap_s=(1.0 if mode=="enterprise" else .25) if gap_s is None else gap_s
    if mode not in ("enterprise","channel") or (mode=="enterprise" and not 1<=gap_s<=3) or (mode=="channel" and gap_s!=.25):
        raise ValueError("gap violates delivery mode")
    cursor=_sample(.60)
    cues=[]
    for shot,path in zip(shots,wavs):
        _,meta=read_cue(path)
        end=cursor+meta["samples"]
        if end>MAX_SAMPLES:
            raise ValueError("narration exceeds 120s")
        text=shot["caption"]
        cues.append({"start_s":cursor/RATE,"end_s":end/RATE,"display":text,"tts":compile_tts_text(text)})
        cursor=end+_sample(gap_s)
    if not cues:
        raise ValueError("no cues")
    duration=cues[-1]["end_s"]+.5
    if duration>120:
        raise ValueError("narration exceeds 120s")
    result["timeline"]={"schema_version":"1.0","duration_s":duration,"delivery_mode":"muxed_audio","cues":cues}
    return result

def assemble_cues(timeline,wavs,output):
    cues=timeline["cues"]
    if not cues or len(cues)!=len(wavs):
        raise ValueError("exactly one WAV per cue required")
    total=_sample(timeline["duration_s"])
    if total<1:
        raise ValueError("empty timeline")
    output=Path(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    cursor=0
    evidence=[]
    with tempfile.TemporaryDirectory(dir=output.parent) as td:
        stage=Path(td)/"voice.wav"
        with wave.open(str(stage),"wb") as target:
            target.setnchannels(1); target.setsampwidth(2); target.setframerate(RATE)
            for cue,path in zip(cues,wavs):
                start,end=_sample(cue["start_s"]),_sample(cue["end_s"])
                data,meta=read_cue(path)
                if start<cursor or end<=start or end>total or end-start!=meta["samples"]:
                    raise ValueError("measured cue duration differs from timeline")
                target.writeframesraw(b"\x00\x00"*(start-cursor))
                target.writeframesraw(data)
                evidence.append({**meta,"start_sample":start,"end_sample":end})
                cursor=end
            target.writeframesraw(b"\x00\x00"*(total-cursor))
        os.link(stage,output)
    return {"samples":total,"sample_rate":RATE,"cues":evidence,"word_alignment":"NOT_RUN","voice_authorized":False}
