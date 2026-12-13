"""Render industrial drafts and verify signed review evidence."""
import argparse
import json
from pathlib import Path
from .assets import AssetCatalog,DEFAULT_BACKGROUND
from .asset_store import DEFAULT_ASSETS, restore
from .contracts import validate,validate_handoff
from .poster import render_poster,export_svg,render_story_sheet
from .engine_v10_1.v10_1_tts import ShotTiming,compile_tts_text
from .engine_v10_1.v10_2_srt_writer import export_dual_srt

def load(path):
    path=Path(path)
    if path.stat().st_size>2*1024*1024:
        raise ValueError("JSON input exceeds 2 MiB")
    def pairs(items):
        result={}
        for key,value in items:
            if key in result: raise ValueError(f"duplicate JSON key: {key}")
            result[key]=value
        return result
    return json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=pairs)

def checked_inputs(job,catalog):
    if not isinstance(job,dict) or set(job)!={"knowledge","assets","storyboard","timeline"}:
        raise ValueError("expected four named job objects")
    return validate_handoff(job["knowledge"],job["assets"],job["storyboard"],job["timeline"],catalog)

def export_draft(job,out,assets_root=DEFAULT_ASSETS,*,font_path=None,poster=False):
    if assets_root == DEFAULT_ASSETS:
        restore(current_only=True)
    catalog=AssetCatalog(assets_root)
    checked=checked_inputs(job,catalog)
    knowledge,assets,timeline=job["knowledge"],job["assets"],job["timeline"]
    if timeline["delivery_mode"]!="silent_srt":
        raise ValueError("draft entrypoint cannot claim real audio; use verified per-cue audio pipeline")
    if poster and not font_path:
        raise ValueError("explicit font required for poster")
    cues=timeline["cues"]
    for cue in cues:
        if cue["tts"]!=compile_tts_text(cue["display"]):
            raise ValueError("TTS differs from deterministic compiler")
    shots=[ShotTiming(i,c["start_s"],c["end_s"],[(c["start_s"],c["end_s"],c["display"],c["tts"])]) for i,c in enumerate(cues,1)]
    out=Path(out)
    out.mkdir(parents=True,exist_ok=False)
    display,tts=export_dual_srt(shots,str(out),knowledge["slug"],duration_s=timeline["duration_s"])
    artifacts={"display_srt":str(Path(display).name),"tts_srt":str(Path(tts).name)}
    if poster:
        for spec in ("16x9_4k","9x16_4k","1x1_card"):
            name=f"{spec}.png"
            bg_cfg=assets["background"]["local_path"]
            spec_bg=None if (spec=="9x16_4k" and bg_cfg==DEFAULT_BACKGROUND) else bg_cfg
            render_poster(assets_root,out/name,knowledge,assets["nodes"],font_path=font_path,spec=spec,mode=assets["mode"],background_path=spec_bg)
            artifacts[spec]=name
        detailed = [(i, shot) for i, shot in enumerate(job["storyboard"]["shots"], 1)
                    if shot.get("fields")]
        for start in range(0, len(detailed), 5):
            key = f"details_{start//5+1}"
            render_story_sheet(out/(key+".png"), knowledge, detailed[start:start+5],
                               font_path=font_path, mode=assets["mode"])
            artifacts[key] = key+".png"
        export_svg(out/"diagram.svg",knowledge["title"],assets["nodes"],knowledge["scope"],mode=assets["mode"])
        artifacts["svg"]="diagram.svg"
    result={"contract":checked,"artifacts":artifacts,"status":"draft","delivery_mode":"silent_srt","release_eligible":False,
            "gates":{f"G{i:02d}":"NOT_RUN" for i in range(1,12)}}
    (out/"manifest.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    v=sub.add_parser("validate")
    v.add_argument("kind",choices=("knowledge","assets","storyboard","timeline","review","job"))
    v.add_argument("input",type=Path)
    v.add_argument("--assets-root",type=Path,default=DEFAULT_ASSETS)
    d=sub.add_parser("draft")
    d.add_argument("input",type=Path)
    d.add_argument("--out",type=Path,required=True)
    d.add_argument("--assets-root",type=Path,default=DEFAULT_ASSETS)
    d.add_argument("--font",type=Path)
    d.add_argument("--poster",action="store_true")
    e=sub.add_parser("episode")
    e.add_argument("input",type=Path)
    e.add_argument("--out",type=Path,required=True)
    e.add_argument("--assets-root",type=Path,default=DEFAULT_ASSETS)
    e.add_argument("--font",type=Path,required=True)
    e.add_argument("--wav",type=Path,action="append",help="one local PCM16/48kHz mono WAV per shot, in order")
    q=sub.add_parser("inspect")
    q.add_argument("directory",type=Path)
    r=sub.add_parser("review", aliases=["review-packet"], help="verify signed release evidence")
    r.add_argument("directory",type=Path)
    r.add_argument("--packet",type=Path,required=True)
    r.add_argument("--signature",type=Path,required=True)
    r.add_argument("--reviewer-key",type=Path,required=True,help="trusted operator-configured public key, never from untrusted packet")
    r.add_argument("--evidence-dir",type=Path,required=True)
    args=parser.parse_args()
    if args.command in {"review", "review-packet"}:
        from .review_bundle import verify_release_packet
        report = verify_release_packet(
            args.directory, args.packet, args.signature, args.reviewer_key, args.evidence_dir
        )
        print(json.dumps(report, ensure_ascii=False, indent=2))
        if args.command == "review" and report["status"] != "review_packet_complete":
            raise SystemExit(1)
        return
    if args.command=="inspect":
        from .inspection import inspect_episode
        print(json.dumps(inspect_episode(args.directory,load(args.directory/"manifest.json")),ensure_ascii=False,indent=2))
        return
    data=load(args.input)
    uses_assets = args.command == "episode" or (args.command == "validate" and args.kind == "job")
    if uses_assets and args.assets_root == DEFAULT_ASSETS:
        restore(current_only=True)
    if args.command=="validate":
        result=checked_inputs(data,AssetCatalog(args.assets_root)) if args.kind=="job" else {"status":"validated","kind":args.kind} if validate(args.kind,data) is data else None
    elif args.command=="episode":
        from .episode import render_episode
        result=render_episode(data,args.out,args.assets_root,font_path=args.font,wavs=args.wav)
    else:
        result=export_draft(data,args.out,args.assets_root,font_path=args.font,poster=args.poster)
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__":
    main()
