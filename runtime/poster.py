"""Render complete engineering posters and bounded SVG topology from current assets."""
import html
import os
import tempfile
from pathlib import Path
from PIL import Image,ImageDraw,ImageEnhance
from .assets import AssetCatalog, DEFAULT_BACKGROUND
from .branding import assert_neutral,background
from .layout import Box,grid,poster_regions,topology
from .fonts import draw_fitted, draw_aligned, fit_text

PRESETS={"16x9_4k":(3840,2160),"9x16_4k":(2160,3840),"1x1_card":(2160,2160)}
STATES={"idle":"#64748B","running":"#10B981","comm":"#06B6D4","alarm":"#F59E0B","fault":"#EF4444","offline":"#475569"}

def _text(value):
    if not isinstance(value,str) or not value.strip():
        raise ValueError("required nonempty text")
    return value

def normalize_nodes(nodes):
    if not isinstance(nodes,list) or not nodes:
        raise ValueError("nodes must be a nonempty list")
    out=[]
    for n in nodes:
        if not isinstance(n,dict):
            raise ValueError("invalid node")
        ident=n.get("asset_id",n.get("device_id"))
        label=n.get("display_name",n.get("label"))
        if ("asset_id" in n and "device_id" in n and n["asset_id"]!=n["device_id"]) or ("display_name" in n and "label" in n and n["display_name"]!=n["label"]):
            raise ValueError("conflicting node aliases")
        state=n.get("state","running")
        if state not in STATES:
            raise ValueError("unknown state")
        if "state_color" in n and n["state_color"]!=STATES[state]:
            raise ValueError("state color mismatch")
        out.append({"device_id":_text(ident),"label":_text(label),"state":state})
    return out

def prepare_device_image(source,info,state,max_box=None):
    dev=source.convert("RGBA")
    if state=="offline":
        dev=ImageEnhance.Color(dev).enhance(.15)
        dev.putalpha(dev.getchannel("A").point(lambda v:round(v*.65)))
    # Crop only transparent padding of verified HD images. Keep
    # legacy assets under their existing no-upscale guard.
    if info["resolution_tier"]=="hd_1024":
        bounds=dev.getchannel("A").getbbox()
        if bounds is None:
            raise ValueError("empty device alpha")
        dev=dev.crop(bounds)
        box=max_box if max_box is not None else (info["render_px"],info["render_px"])
    else:
        limit=info["render_px"]
        box=(min(max_box[0],limit),min(max_box[1],limit)) if max_box is not None else (limit,limit)
    dev.thumbnail(box,Image.Resampling.LANCZOS)
    return dev

def _save(image,out):
    path=Path(out)
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as temp:
        staged=Path(temp)/"poster.png"
        image.convert("RGB").save(staged,"PNG")
        os.link(staged,path)

def _draw_points(draw, points, area, font_path):
    # Measure every row before drawing so dense content can use a compact layout.
    row_h = area.height // len(points)
    if row_h >= 100:
        rows = [Box(area.x1, area.y1+i*row_h, area.x2, area.y1+(i+1)*row_h)
                for i in range(len(points))]
        bodies = [Box(r.x1+150, r.y1+12, r.x2, r.y2-12) for r in rows]
        try:
            size = min(fit_text(draw, text, box, font_path, 68, 34)[0].size
                       for text, box in zip(points, bodies))
        except ValueError:
            pass
        else:
            for i, (text, r, box) in enumerate(zip(points, rows, bodies), 1):
                if i > 1:
                    draw.line((r.x1, r.y1, r.x2, r.y1), fill="#304862", width=3)
                draw_aligned(draw, f"{i:02}", Box(r.x1,r.y1,r.x1+108,r.y2),
                             font_path, 62, 24, "#56DDE9")
                draw_aligned(draw, text, box, font_path, size, 34, left=True)
            return
    body = "\n".join(f"{i}. {text}" for i, text in enumerate(points, 1))
    draw_fitted(draw, body, area, font_path, 48, 22)


def render_poster(assets_root,out_png,knowledge,nodes,*,font_path,spec="16x9_4k",mode="channel",background_path=None):
    width,height=PRESETS[spec]
    title,subtitle,version,scope=(_text(knowledge[k]) for k in ("title","subtitle","version","scope"))
    points,refs=knowledge["points"],knowledge["references"]
    if not isinstance(points,list) or not points or not isinstance(refs,list) or not refs:
        raise ValueError("points and references must be nonempty lists")
    points,refs=list(map(_text,points)),list(map(_text,refs))
    nodes=normalize_nodes(nodes)
    regions=poster_regions(width,height)
    catalog=AssetCatalog(assets_root)
    if mode=="enterprise":assert_neutral(knowledge,nodes)
    im=background(catalog,(width,height),mode,image_mode="RGBA",background_path=background_path)
    if mode == "channel":
        im = Image.blend(im, Image.new("RGBA", im.size, "#061224"), .56)
    draw=ImageDraw.Draw(im)
    def panel(b):
        draw.rounded_rectangle((b.x1,b.y1,b.x2,b.y2),radius=20,fill="#102039",outline="#304862",width=3)
    def inset(b,p=35): return Box(b.x1+p,b.y1+p,b.x2-p,b.y2-p)
    h=regions["header"]
    draw_aligned(draw, title, Box(h.x1,h.y1,h.x2,h.y1+175), font_path, 112, 32, left=True)
    draw_aligned(draw, subtitle, Box(h.x1,h.y1+180,h.x2,h.y2), font_path, 62, 24, "#72E5F2", left=True)
    d=regions["devices"]
    panel(d)
    cols = 2 if len(nodes) == 4 else min(3, len(nodes))
    cards = grid(inset(d), len(nodes), cols, gap=24, min_width=170, min_height=165)
    remainder = len(nodes) % cols
    if remainder:
        shift = (cards[cols-1].x2 - cards[-1].x2) // 2
        cards[-remainder:] = [Box(b.x1+shift,b.y1,b.x2+shift,b.y2) for b in cards[-remainder:]]
    for node,card in zip(nodes,cards):
        color=STATES[node["state"]]
        draw.rounded_rectangle((card.x1,card.y1,card.x2,card.y2),radius=12,fill="#182D49",outline="#294660",width=3)
        max_w,max_h=card.width-36,card.height*2//3
        top = card.y1 + max(8, card.height//12)
        res=catalog.resolve_device(node["device_id"],max(max_w,max_h))
        with Image.open(res["path"]) as source:
            dev=prepare_device_image(source,res,node["state"],(max_w,max_h))
            im.alpha_composite(dev,(card.cx-dev.width//2,top+(max_h-dev.height)//2))
        label_box=Box(card.x1+12,top+max_h,card.x2-12,card.y2-10)
        draw_aligned(draw, node["label"], label_box, font_path, 58, 18)
        draw.rounded_rectangle((card.cx-58,card.y2-8,card.cx+58,card.y2), radius=4, fill=color)
    p=regions["points"]
    panel(p)
    _draw_points(draw, points, inset(p), font_path)
    f=regions["footer"]
    footer="适用范围："+scope+"\n版本："+version+"\n参考依据："+" | ".join(refs)
    draw_fitted(draw,footer,f,font_path,40,18,"#D4E3F2")
    _save(im,out_png)
    return {"path":str(out_png),"size":(width,height),"spec":spec,"points_rendered":len(points),"references_rendered":len(refs)}

def export_svg(out_svg,title,nodes,scope,*,mode="channel"):
    if mode not in ("channel","enterprise"):raise ValueError("invalid mode")
    if mode=="enterprise":assert_neutral(title,nodes,scope)
    title,scope=_text(title),_text(scope)
    nodes=normalize_nodes(nodes)
    boxes,links=topology(len(nodes))
    # Conservative bounds for SVG text; actual font rendering must be separately checked.
    if len(title)>60 or len(scope)>85 or any(len(n["label"])>max(4,b.width//18) for n,b in zip(nodes,boxes)):
        raise ValueError("SVG label too long; split diagram")
    lines=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 900">',
           '<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0 0L10 5L0 10z" fill="#F59E0B"/></marker></defs>',
           '<rect width="1920" height="900" fill="#0A1222"/>',
           f'<text x="110" y="110" fill="white" font-size="32">{html.escape(title)}</text>']
    for x1,x2,y in links:
        lines.append(f'<line x1="{x1}" x2="{x2}" y1="{y}" y2="{y}" stroke="#06B6D4" stroke-width="4" marker-end="url(#a)"/>')
    for n,b in zip(nodes,boxes):
        lines.append(f'<rect x="{b.x1}" y="{b.y1}" width="{b.width}" height="{b.height}" rx="12" fill="#102039" stroke="{STATES[n["state"]]}"/>')
        lines.append(f'<text x="{b.cx}" y="{b.cy}" text-anchor="middle" fill="white" font-size="18">{html.escape(n["label"])}</text>')
    lines.extend([f'<text x="110" y="790" fill="white" font-size="20">{html.escape(scope)}</text>','</svg>'])
    path=Path(out_svg)
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("x",encoding="utf-8") as stream:
        stream.write("\n".join(lines))
    return str(path)


def draw_fields(draw, fields, area, font_path, scale=1):
    """Draw the same ordered label/value pairs in a shot and its reference sheet."""
    cells = grid(area, len(fields), len(fields), gap=round(10*scale),
                 min_width=round(100*scale), min_height=round(64*scale))
    pad = round(6*scale)
    for cell, field in zip(cells, fields):
        draw.rounded_rectangle((cell.x1, cell.y1, cell.x2, cell.y2),
                               radius=round(10*scale), fill="#182F49")
        draw_aligned(draw, field["label"], Box(cell.x1+pad, cell.y1, cell.x2-pad, cell.cy),
                     font_path, round(23*scale), round(12*scale), "#99CEDF")
        draw_aligned(draw, field["value"], Box(cell.x1+pad, cell.cy, cell.x2-pad, cell.y2),
                     font_path, round(31*scale), round(13*scale), "#FFCE80")
        if field.get("focus"):
            draw.line((cell.x1+pad, cell.y2-2, cell.x2-pad, cell.y2-2),
                      fill="#FFBB53", width=round(3*scale))


def render_story_sheet(out_png, knowledge, shots, *, font_path, mode="channel"):
    """Render up to five detailed shots on a landscape reference sheet."""
    if mode == "enterprise":
        assert_neutral(knowledge, shots)
    if not 1 <= len(shots) <= 5:
        raise ValueError("expected one to five shots per sheet")
    im = Image.new("RGB", (3840, 2160), "#081528")
    draw = ImageDraw.Draw(im)
    draw_aligned(draw, knowledge["title"], Box(110, 50, 3730, 205),
                 font_path, 94, 34, left=True)
    draw_aligned(draw, knowledge["scope"], Box(110, 205, 3730, 300),
                 font_path, 46, 24, "#75DFED", left=True)
    rows = grid(Box(100, 340, 3740, 1970), len(shots), 1, gap=20)
    for row, (number, shot) in zip(rows, shots):
        y = row.cy
        draw.rounded_rectangle((row.x1,row.y1,row.x2,row.y2), radius=24, fill="#102039")
        draw_aligned(draw, f"{number:02}", Box(125,y-95,255,y+95), font_path, 72, 36, "#52E0E5")
        draw_aligned(draw, shot["title"], Box(290,y-119,1430,y-19), font_path, 58, 26, left=True)
        draw_aligned(draw, shot["caption"], Box(290,y-10,1430,y+122), font_path, 42, 23,
                     "#C8DEEF", left=True)
        if shot["packet_label"]:
            draw_aligned(draw, shot["packet_label"], Box(1490,y-136,3700,y-46),
                         font_path, 48, 22, "#EDF7FF", left=True)
        draw_fields(draw, shot["fields"], Box(1490,y-35,3700,y+125), font_path, 1.65)
    draw_aligned(draw, knowledge["version"], Box(110,2000,3730,2110),
                 font_path, 42, 24, "#99CEDF", left=True)
    _save(im, out_png)


def render_poster_set(job, out, assets_root, font_path):
    """Share the exact poster presets and field sheets across drafts and episodes."""
    knowledge, assets = job["knowledge"], job["assets"]
    artifacts = {}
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
    return artifacts
