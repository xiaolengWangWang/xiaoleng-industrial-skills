#!/usr/bin/env python3
"""
v10_poster.py — V10.3.5 Hardened 4K Poster & Knowledge Card Renderer.
Closes V10.1.0 Re-Audit findings:
  - A02 (P0): ASCII whitelist + safe_join() root confinement for all output paths
  - A06 (P1): wrap_text_preserve_newlines() preserves hard '\n', verifies visible-text invariance, rejects empty points
  - A09 (P1): Renders knowledge version, scope, and concise references on poster; keeps full references in manifest.json
  - A12 (P1): Atomic staging write + SHA256 manifest verification shared with video pipeline
"""

import json
import os
import re
from pathlib import Path
from PIL import Image, ImageDraw

import v10_audit as audit
import v10_engine as v10

SPECS = {
    "16x9_4k": (3840, 2160),
    "9x16_4k": (2160, 3840),
    "1x1_card": (2160, 2160),
}


def wrap_text_preserve_newlines(draw, text: str, font, max_w: int) -> list:
    """
    Wrap text to fit max_w while strictly preserving hard '\n' line breaks (A06).
    Verifies non-whitespace visible characters are 100% preserved before & after wrapping.
    """
    if not isinstance(text, str):
        raise TypeError("text must be str")
    if draw is None:
        draw = ImageDraw.Draw(Image.new("RGB", (16, 16)))

    paragraphs = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out_lines = []
    for para in paragraphs:
        if para == "":
            out_lines.append("")
            continue
        cur = ""
        for ch in para:
            cand = cur + ch
            bb = draw.textbbox((0, 0), cand, font=font)
            if cur and (bb[2] - bb[0]) > max_w:
                out_lines.append(cur)
                cur = ch
            else:
                cur = cand
        if cur:
            out_lines.append(cur)

    # Visible-text invariance verification
    vis_in = re.sub(r"\s+", "", text)
    vis_out = re.sub(r"\s+", "", "".join(out_lines))
    if vis_in != vis_out:
        raise ValueError(f"wrap_text_preserve_newlines lost characters: {vis_in!r} != {vis_out!r}")
    return out_lines


def validate_knowledge_doc(doc: dict) -> dict:
    """Validate knowledge JSON schema before rendering any poster (A02/A05/A06/A09)."""
    if not isinstance(doc, dict):
        raise ValueError("knowledge doc must be a dict")
    slug = audit.validate_ascii_identifier(doc.get("slug", ""), "slug")
    title = doc.get("title", "")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("knowledge doc missing required non-empty 'title'")
    points = doc.get("points", [])
    if not isinstance(points, list) or not points or not all(isinstance(p, str) and p.strip() for p in points):
        raise ValueError("knowledge doc 'points' must be a non-empty list of non-empty strings")
    scope = doc.get("scope", "")
    if not isinstance(scope, str) or not scope.strip():
        raise ValueError("knowledge doc missing required 'scope' (适用范围)")
    refs = doc.get("references", [])
    if not isinstance(refs, list) or not refs or not all(isinstance(r, str) and r.strip() for r in refs):
        raise ValueError("knowledge doc 'references' must be a non-empty list of source strings")
    return {
        "slug": slug,
        "title": title.strip(),
        "subtitle": str(doc.get("subtitle", "")).strip(),
        "version": str(doc.get("version", v10.VERSION)).strip() or v10.VERSION,
        "scope": scope.strip(),
        "points": [p.strip() for p in points],
        "references": [r.strip() for r in refs],
    }


def _measure_block(draw, text, font, width, stroke=0):
    lines = wrap_text_preserve_newlines(draw, text, font, width - 2*stroke)
    boxes = [draw.textbbox((0,0), ln, font=font, stroke_width=stroke) for ln in lines]
    if any(b[2]-b[0] > width for b in boxes):
        raise ValueError("A glyph exceeds poster text width")
    ascent, descent = font.getmetrics()
    line_h = max(ascent+descent+2*stroke, max((b[3]-b[1] for b in boxes),default=0)+2)
    return lines, boxes, line_h, len(lines)*line_h


def _render_single_spec(kdoc: dict, spec_name: str, out_path: Path):
    W,H=SPECS[spec_name]
    canvas=Image.new("RGB",(W,H),v10.BG_SKY_TOP); d=ImageDraw.Draw(canvas)
    scale=min(W,H)/1080.0
    pad=int(54*scale); gap=int(15*scale); inner=int(24*scale); width=W-2*pad
    texts=[kdoc['title'],kdoc['subtitle'],kdoc['scope'],kdoc['version'],*kdoc['points'],*kdoc['references']]
    for txt in texts:
        missing=audit.check_font_glyphs(txt,v10.get_font(28))
        if missing: raise ValueError(f"Unsupported poster glyphs: {missing}")
    # The complete block list is measured before any drawing. Fit or fail, never slice or break.
    layout=None
    for factor in (1.0,.94,.88,.82,.76,.70):
        specs=[('brand','小冷 · 工业知识',24,v10.AMBER),('title',kdoc['title'],48,v10.CYAN)]
        if kdoc['subtitle']: specs.append(('subtitle',kdoc['subtitle'],26,v10.WHITE))
        specs.append(('scope',f"版本 {kdoc['version']}  |  适用范围：{kdoc['scope']}",22,v10.AMBER))
        specs.extend(('point',f'{i+1:02d}. {pt}',32,v10.WHITE) for i,pt in enumerate(kdoc['points']))
        specs.append(('refs','参考来源：'+' | '.join(kdoc['references']),19,(165,198,228)))
        blocks=[]; y=pad
        for kind,txt,sz,col in specs:
            f=v10.get_font(max(24,int(sz*scale*factor)))
            inset=inner if kind in ('point','scope') else 0
            lines,boxes,lh,bh=_measure_block(d,txt,f,width-2*inset)
            h=bh+2*inset
            blocks.append((kind,txt,col,f,inset,lines,boxes,lh,y,h)); y+=h+gap
        if y-gap<=H-pad:
            layout=blocks; break
    if layout is None: raise ValueError(f"Poster content exceeds {spec_name} safe area; shorten or split into separate posters")
    grid=max(1,int(64*scale))
    for x in range(0,W,grid): d.line((x,0,x,H),fill=(22,36,60),width=2)
    for y in range(0,H,grid): d.line((0,y,W,y),fill=(22,36,60),width=2)
    d.rectangle((0,0,W,int(8*scale)),fill=v10.CYAN)
    point_idx=0; drawn=[]
    # Extra vertical space is distributed among knowledge cards for balanced composition.
    n=sum(b[0]=='point' for b in layout); extra=max(0,H-pad-(layout[-1][-2]+layout[-1][-1]))//max(1,n)
    offset=0
    for kind,txt,col,f,inset,lines,boxes,lh,y,h in layout:
        y+=offset; added=extra if kind=='point' else 0
        if kind in ('point','scope'):
            edge=[v10.CYAN,v10.EMERALD,v10.AMBER,v10.PURPLE][point_idx%4] if kind=='point' else v10.AMBER
            d.rounded_rectangle((pad,y,W-pad,y+h+added),radius=int(16*scale),fill=(14,26,44),outline=edge,width=max(2,int(2*scale)))
            if kind=='point': point_idx+=1
        yy=y+inset+added//2
        for ln,bb in zip(lines,boxes):
            d.text((pad+inset-bb[0],yy-bb[1]),ln,font=f,fill=col); yy+=lh
            drawn.append(ln)
        offset+=added
    expected=''.join(b[1] for b in layout)
    if re.sub(r'\s+','',expected)!=re.sub(r'\s+','',''.join(drawn)):
        raise ValueError('Poster visible-text integrity failure')
    tmp_path=out_path.with_suffix('.tmp.png'); canvas.save(tmp_path,format='PNG'); os.replace(tmp_path,out_path)


def render_poster_bundle(knowledge_doc: dict, out_dir: Path, specs=None) -> dict:
    """
    Render requested poster specs into an isolated directory with atomic writes
    and a SHA256-verified poster_manifest.json containing full references (A02/A06/A09/A12).
    """
    kdoc = validate_knowledge_doc(knowledge_doc)
    out_root = Path(out_dir).resolve()
    out_root.mkdir(parents=True, exist_ok=True)
    target_specs = list(SPECS.keys() if specs is None else specs)
    if not target_specs or len(set(target_specs))!=len(target_specs) or any(sp not in SPECS for sp in target_specs):
        raise ValueError("Poster specs must be unique supported names")
    files_meta = []

    for sp in target_specs:
        if sp not in SPECS:
            raise ValueError(f"Unknown poster spec: {sp!r}")
        out_p = audit.safe_join(out_root, f"{kdoc['slug']}_{sp}.png")
        _render_single_spec(kdoc, sp, out_p)
        files_meta.append({
            "spec": sp,
            "file": out_p.name,
            "size": list(SPECS[sp]),
            "sha256": audit.sha256_file(out_p),
        })

    manifest = {
        "engine_version": v10.ENGINE_VERSION,
        "product_version": v10.VERSION,
        "slug": kdoc["slug"],
        "title": kdoc["title"],
        "version": kdoc["version"],
        "scope": kdoc["scope"],
        "references": kdoc["references"],
        "points": kdoc["points"],
        "subtitle": kdoc["subtitle"],
        "outputs": files_meta,
    }
    mf_path = audit.safe_join(out_root, f"{kdoc['slug']}_poster_manifest.json")
    audit.atomic_write_bytes(mf_path, json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest


if __name__ == "__main__":
    import argparse, tempfile
    parser=argparse.ArgumentParser(description="Xiaoleng 4K poster renderer")
    parser.add_argument("knowledge",type=Path,help="UTF-8 JSON or TXT containing knowledge object")
    parser.add_argument("--out-dir",type=Path,default=Path("out_posters"))
    parser.add_argument("--spec",choices=SPECS,action="append")
    args=parser.parse_args(); args.out_dir.mkdir(parents=True,exist_ok=True)
    output=Path(tempfile.mkdtemp(prefix=f"poster_v{v10.VERSION}_",dir=args.out_dir))
    print(json.dumps(render_poster_bundle(json.loads(args.knowledge.read_text(encoding="utf-8")),output,args.spec),ensure_ascii=False,indent=2))
    print(f"[OUTPUT] {output}")
