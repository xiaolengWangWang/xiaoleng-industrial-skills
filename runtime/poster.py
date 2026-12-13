"""Render complete engineering posters and bounded SVG topology from current assets."""
import html
import os
import tempfile
from pathlib import Path
from PIL import Image,ImageDraw,ImageEnhance
from .assets import AssetCatalog
from .branding import assert_neutral,background
from .layout import Box,grid,poster_regions,topology
from .fonts import draw_fitted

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
    draw=ImageDraw.Draw(im)
    def panel(b):
        draw.rounded_rectangle((b.x1,b.y1,b.x2,b.y2),radius=20,fill="#102039",outline="#38BDF8",width=3)
    def inset(b,p=35): return Box(b.x1+p,b.y1+p,b.x2-p,b.y2-p)
    h=regions["header"]
    draw_fitted(draw,title,Box(h.x1,h.y1,h.x2,h.y1+145),font_path,80,32)
    draw_fitted(draw,subtitle,Box(h.x1,h.y1+155,h.x2,h.y2),font_path,48,24)
    d=regions["devices"]
    panel(d)
    for node,card in zip(nodes,grid(inset(d),len(nodes),min(3,len(nodes)),gap=24,min_width=170,min_height=165)):
        color=STATES[node["state"]]
        draw.rounded_rectangle((card.x1,card.y1,card.x2,card.y2),radius=12,fill="#182D49",outline=color,width=4)
        max_w,max_h=card.width-24,card.height*2//3
        res=catalog.resolve_device(node["device_id"],max(max_w,max_h))
        with Image.open(res["path"]) as source:
            dev=prepare_device_image(source,res,node["state"],(max_w,max_h))
            im.alpha_composite(dev,(card.cx-dev.width//2,card.y1+8+(max_h-dev.height)//2))
        label_box=Box(card.x1+12,card.y1+max_h+10,card.x2-12,card.y2-10)
        draw_fitted(draw,node["label"],label_box,font_path,36,18)
    p=regions["points"]
    panel(p)
    body="\n".join(f"{i}. {text}" for i,text in enumerate(points,1))
    draw_fitted(draw,body,inset(p),font_path,48,22)
    f=regions["footer"]
    footer="适用范围："+scope+"\n版本："+version+"\n参考依据："+" | ".join(refs)
    draw_fitted(draw,footer,f,font_path,32,18)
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
