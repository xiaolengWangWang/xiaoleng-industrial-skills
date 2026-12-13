"""Versioned local JSON schemas and cross-object semantic validation."""
import json
import math
from pathlib import Path
from jsonschema import Draft202012Validator
from .poster import STATES,normalize_nodes
from .branding import assert_neutral
from .engine_v10_1.v10_2_srt_writer import balance_two_lines

ROOT=Path(__file__).resolve().parents[1]/"schemas"
NAMES={"knowledge","assets","storyboard","timeline","review"}

def _finite(value):
    if isinstance(value,float) and not math.isfinite(value):
        raise ValueError("non-finite number")
    if isinstance(value,dict):
        for v in value.values(): _finite(v)
    elif isinstance(value,list):
        for v in value: _finite(v)

def validate(name,data):
    if name not in NAMES:
        raise ValueError("unknown contract")
    _finite(data)
    schema=json.loads((ROOT/f"{name}.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(data)
    return data

def validate_handoff(knowledge,assets,storyboard,timeline,catalog):
    for name,value in (("knowledge",knowledge),("assets",assets),("storyboard",storyboard),("timeline",timeline)):
        validate(name,value)
    if storyboard["knowledge_slug"]!=knowledge["slug"]:
        raise ValueError("knowledge slug mismatch")
    if any("待核实" in reference for reference in knowledge["references"]):
        raise ValueError("unverified technical source")
    if assets["mode"]=="enterprise":
        assert_neutral(knowledge,assets["nodes"],storyboard,timeline["cues"])
    canvas=assets["canvas"]
    if (canvas["width"],canvas["height"]) not in ((1920,1080),(2560,1440),(3840,2160)):
        raise ValueError("canvas mismatch")
    catalog.resolve_background(assets["background"]["local_path"])
    if assets["mascot"]:
        mascot=assets["mascot"]
        if mascot["local_path"]!=f"assets/characters/{mascot['mascot_id']}.png":
            raise ValueError("mascot path mismatch")
        catalog.resolve_mascot(assets["mode"],mascot["mascot_id"])
    else:
        catalog.resolve_mascot(assets["mode"],None)
    normalized=normalize_nodes(assets["nodes"])
    ids={node["device_id"] for node in normalized}
    if len(ids)!=len(normalized):
        raise ValueError("duplicate asset IDs in manifest")
    canonical_ids={}
    for node in normalized:
        canonical=catalog.canonical_device_id(node["device_id"])
        if canonical in canonical_ids:
            raise ValueError(f"duplicate canonical device in manifest: {node['device_id']} -> {canonical}")
        canonical_ids[canonical]=node["device_id"]
    hd=0
    for node in assets["nodes"]:
        registered=catalog.resolve_device(node["asset_id"],320)
        if node["local_path"]!=f"assets/devices/{node['asset_id']}.png" or node["resolution_tier"]!=registered["resolution_tier"]:
            raise ValueError("asset metadata mismatch")
        hd+=node["resolution_tier"]=="hd_1024"
    legacy=len(normalized)-hd
    if assets["resolution_audit"]!={"hd_1024_count":hd,"legacy_count":legacy,"needs_upscale_caution":bool(legacy)}:
        raise ValueError("asset resolution audit mismatch")
    shots=storyboard["shots"]
    pace={"fast":(3,4,24,31),"standard":(4,5,34,44),"deep":(6,9,60,120)}[storyboard["pacing"]]
    if not pace[0]<=len(shots)<=pace[1] or not pace[2]<=timeline["duration_s"]<=pace[3]:
        raise ValueError("pacing profile mismatch")
    if shots[-1]["kind"]!="outro" or any(s["kind"]=="outro" for s in shots[:-1]):
        raise ValueError("outro must appear exactly once at end")
    if any(not set(s["asset_ids"]).issubset(ids) for s in shots):
        raise ValueError("unregistered storyboard asset")
    cues=timeline["cues"]
    if len(cues)!=len(shots):
        raise ValueError("one cue per shot required by this contract")
    prev=0
    for shot,cue in zip(shots,cues):
        if cue["display"]!=shot["caption"]:
            raise ValueError("storyboard/subtitle text mismatch")
        if cue["start_s"]<prev or cue["end_s"]<=cue["start_s"] or cue["end_s"]>timeline["duration_s"]:
            raise ValueError("timeline overlap or invalid boundary")
        balance_two_lines(cue["display"])
        balance_two_lines(cue["tts"])
        prev=cue["end_s"]
    if cues[0]["start_s"]<.6 or timeline["duration_s"]-prev<.499:
        raise ValueError("missing cover or tail interval")
    return {"status":"validated","knowledge_slug":knowledge["slug"],"shots":len(shots),"delivery_mode":timeline["delivery_mode"]}
