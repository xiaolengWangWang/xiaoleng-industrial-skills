"""Full draft episode: one native encoder, frame-quantized subtitles, sample-bound audio."""
import copy
import json
import math
import tempfile
from zipfile import ZipFile
from .poster import render_poster_set
from pathlib import Path
from PIL import Image,ImageDraw
from .assets import AssetCatalog
from .branding import background
from .contracts import validate_handoff
from .video import VideoRenderer,PRESETS,smoothstep
from .fonts import draw_fitted, draw_aligned
from .layout import Box
from .audio import mux_audio
from .narration import assemble_cues,build_measured_job
from .release import digest
from .visual_verify import frame_reference,verify_decoded_frames,REFERENCE_FORMAT
from .engine_v10_1.v10_1_tts import ShotTiming,compile_tts_text
from .engine_v10_1.v10_2_srt_writer import export_dual_srt

def frame_schedule(timeline,fps):
    if type(fps) is not int or fps not in (24,30):
        raise ValueError("invalid fps")
    count=round(timeline["duration_s"]*fps)
    cover=math.ceil(.5*fps)
    intervals=[]
    prev=cover
    for cue in timeline["cues"]:
        start=math.ceil(cue["start_s"]*fps-1e-9)
        end=math.ceil(cue["end_s"]*fps-1e-9)
        if not prev<=start<end<=count:
            raise ValueError("invalid frame-quantized cue")
        intervals.append((start,end))
        prev=end
    if not intervals or count-prev<math.floor(.5*fps)-1:
        raise ValueError("missing tail")
    return count,cover,intervals

def _cover(renderer,knowledge,mode,*,background_path=None):
    # Neutral cover uses registered background, never a generated brand claim.
    im=background(renderer.catalog,(renderer.width,renderer.height),mode,background_path=background_path)
    draw=ImageDraw.Draw(im)
    b=renderer.box(Box(140,180,1780,900))
    draw.rounded_rectangle((b.x1,b.y1,b.x2,b.y2),radius=renderer.p(25),fill="#102039")
    for text,box,size in [(knowledge["title"],Box(200,245,1720,485),70),(knowledge["subtitle"],Box(200,510,1720,670),42),(knowledge["version"],Box(200,720,1720,850),30)]:
        draw_fitted(draw,text,renderer.box(box),renderer.font_path,renderer.p(size),renderer.p(18))
    return im

def _chapter(renderer, base, shots, index):
    draw = ImageDraw.Draw(base)
    p = renderer.p
    width = 1700 / len(shots)
    for i, shot in enumerate(shots):
        x = 110 + i*width
        label = f"{i+1:02}  {shot['title']}"
        area = renderer.box(Box(round(x+5), 118, round(x+width-5), 166))
        color = "#6CE6EC" if i == index else "#C1D1E4"
        try:
            draw_aligned(draw, label, area, renderer.font_path, p(25), p(16), color)
        except ValueError:
            # A long title remains available in its own shot header.
            draw_aligned(draw, f"{i+1:02}", area, renderer.font_path, p(25), p(16), color)
        draw.line((p(x+6),p(173),p(x+width-6),p(173)), fill="#33526C", width=p(4))


def _wipe(previous, current, progress):
    """Move a feathered edge across two equally sized, subtitle-free frames."""
    width, height = current.size
    feather = width//6
    edge = round((width+feather)*smoothstep(progress))
    mask = Image.new("L", (width,1))
    mask.paste(255, (0,0,max(0,edge-feather),1))
    ramp = Image.linear_gradient("L").transpose(Image.Transpose.ROTATE_270).resize((feather,1))
    mask.paste(ramp, (edge-feather,0))
    mask = mask.resize((width,height), Image.Resampling.NEAREST)
    # Switch the title and chapter strip together instead of splicing two phrases.
    mask.paste(255 if progress >= .5 else 0, (0,0,width,height//6))
    return Image.composite(current, previous, mask)


def _delivery(stage, job, paths, assets_root, font_path):
    """Keep review inputs separate from the viewer-facing files."""
    posters = render_poster_set(job, stage, assets_root, font_path)
    sidecar = paths["mp4"].with_suffix(".srt")
    sidecar.write_bytes(paths["display_srt"].read_bytes())
    files = {"subtitles": sidecar.name, **posters}
    archive = stage/"delivery.zip"
    slug = job["knowledge"]["slug"]
    with ZipFile(archive, "x") as bundle:
        bundle.write(paths["mp4"], slug+".mp4")
        bundle.write(sidecar, slug+".srt")
        bundle.write(paths["tts_srt"], "tts/"+paths["tts_srt"].name)
        for name in posters.values():
            bundle.write(stage/name, "posters/"+name)
    files["archive"] = archive.name
    return {key: {"file": name, "sha256": digest(stage/name)} for key,name in files.items()}


def render_episode(job,output,assets_root,*,font_path,wavs=None,timeout_s=300):
    if not isinstance(job,dict) or set(job)!={"knowledge","assets","storyboard","timeline"}:
        raise ValueError("invalid job objects")
    job=copy.deepcopy(job)
    catalog=AssetCatalog(assets_root)
    if wavs is not None:
        job=build_measured_job(job,wavs)
    k,a,s,t=(job[key] for key in ("knowledge","assets","storyboard","timeline"))
    validate_handoff(k,a,s,t,catalog)
    if t["delivery_mode"]!=("muxed_audio" if wavs is not None else "silent_srt"):
        raise ValueError("voice files required for audio mode")
    if any(cue["tts"]!=compile_tts_text(cue["display"]) for cue in t["cues"]):
        raise ValueError("TTS differs from deterministic compiler")
    fps=a["canvas"]["fps"]
    resolution=next(name for name,dim in PRESETS.items() if dim==(a["canvas"]["width"],a["canvas"]["height"]))
    renderer=VideoRenderer(assets_root,font_path=font_path,resolution=resolution,fps=fps)
    count,cover,intervals=frame_schedule(t,fps)
    bg_path=a["background"]["local_path"]
    intro=_cover(renderer,k,a["mode"],background_path=bg_path)
    nodes={n["asset_id"]:n for n in a["nodes"]}
    mascot=a["mascot"]["mascot_id"] if a["mascot"] else None
    cache = {}
    def scene(index, active):
        key = (index, active)
        if key not in cache:
            shot=s["shots"][index]
            cache[key]=renderer.prepare(title=shot["title"],episode_tag="",nodes=[nodes[n] for n in shot["asset_ids"]],
                subtitle=t["cues"][index]["display"] if active else "",packet_label=shot["packet_label"] if active else "",
                mode=a["mode"],mascot_id=mascot,background_path=bg_path,
                fields=shot.get("fields") if active else None)
            _chapter(renderer, cache[key][0], s["shots"], index)
        return cache[key]

    def frame_at(i):
        if i < cover:
            return intro
        index = max((j for j,(start,end) in enumerate(intervals) if start<=i), default=0)
        start, end = intervals[index]
        active = start <= i < end
        # Use only silent gaps, never mix the subtitle or packet of another shot.
        next_start = intervals[index+1][0] if index+1 < len(intervals) else None
        transition = min(round(.45*fps), next_start-end) if next_start else 0
        if transition >= 2 and next_start-transition <= i < next_start:
            target = index+1
            progress = (i-(next_start-transition)+1)/transition
            previous = scene(index, False)[0]
        elif i < start:
            target = index
            progress = (i-cover+1)/(start-cover)
            previous = intro
        else:
            target = index
            previous = None
        for key in list(cache):
            if key[0] < index or (key[0] == index and key[1] != active):
                del cache[key]
        frame = renderer.frame(scene(target, active), max(0,i-intervals[target][0])/fps)
        if previous is not None:
            return _wipe(previous, frame, progress)
        progress = max(0, min(1, (i-start+1)/(end-start)))
        p = renderer.p
        width = 1700 / len(intervals)
        x = 110 + index*width + 6
        draw = ImageDraw.Draw(frame)
        draw.line((p(x),p(173),p(x+(width-12)*progress),p(173)), fill="#50DFEB", width=p(5))
        return frame
    output=Path(output)
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as td:
        stage=Path(td)/"episode"
        stage.mkdir()
        shots=[ShotTiming(i,cue["start_s"],cue["end_s"],[(cue["start_s"],cue["end_s"],cue["display"],cue["tts"])]) for i,cue in enumerate(t["cues"],1)]
        display,tts=export_dual_srt(shots,str(stage),k["slug"],duration_s=t["duration_s"])
        silent=stage/"silent.mp4"
        if wavs is not None:
            voice=stage/"voice.wav"
            audio=assemble_cues(t,wavs,voice)
        else:
            audio=None
        reference=stage/"frames.rgb"
        with reference.open("xb") as stream:
            def checked_frame(i):
                image=frame_at(i)
                stream.write(frame_reference(image))
                return image
            media=renderer.encode_frames(silent,count,checked_frame,timeout_s=timeout_s)
        if renderer.checked_frames!=count-cover:
            raise ValueError("incomplete frame geometry evidence")
        geometry={"frames_checked":count,"topology_frames":renderer.checked_frames,"cover_frames":cover,"static_layouts":renderer.checked_static_layouts,"method":"render-time bounds; not decoded-frame OCR or manual visual review"}
        if audio is not None:
            mp4=stage/"episode.mp4"
            mux=mux_audio(silent,voice,mp4,fps=fps)
            media={"g05":mux["g05"],"integrated_lufs":mux["integrated_lufs"],"true_peak_dbtp":mux["true_peak_dbtp"]}
            silent.unlink()
        else:
            mp4=silent
            media={"g05":media["g05"]}
        visual=verify_decoded_frames(mp4,reference,count)
        paths={"mp4":mp4,"display_srt":Path(display),"tts_srt":Path(tts)}
        job_path=stage/"job.json"
        job_path.write_text(json.dumps(job,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
        report={"status":"draft","mode":a["mode"],"job_reference":{"file":job_path.name,"sha256":digest(job_path)},"branding_evidence":{"mode":a["mode"],"channel_mascot":mascot,"background":"neutral_generated" if a["mode"]=="enterprise" else "registered","visual_review":"NOT_RUN"},"release_eligible":False,"delivery_mode":t["delivery_mode"],"frames":count,"fps":fps,
                "timeline":t,"canvas":{"width":renderer.width,"height":renderer.height},"visual_reference":{"file":reference.name,"sha256":digest(reference),"format":REFERENCE_FORMAT},"visual_evidence":visual,"artifacts":{name:path.name for name,path in paths.items()},"hashes":{name:digest(path) for name,path in paths.items()},
                "gates":{f"G{i:02d}":("PASS" if i==5 else "NOT_RUN") for i in range(1,12)},"media":media,
                "audio_evidence":audio,"geometry_evidence":geometry,"voice_authorized":False,"word_alignment":"NOT_RUN"}
        report["delivery"] = _delivery(stage, job, paths, assets_root, font_path)
        (stage/"manifest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        if output.exists() or output.is_symlink():
            raise FileExistsError(output)
        stage.rename(output)
    return report
