"""Native-resolution topology frame and clip renderer using the shared safe layout."""
import math
import os
import re
import subprocess
import tempfile
import threading
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
from .assets import AssetCatalog
from .branding import assert_neutral,background
from .fonts import check_glyphs,draw_aligned
from .layout import Box,topology,assert_regions,assert_inside
from .poster import normalize_nodes,prepare_device_image,STATES,draw_fields
from .engine_v10_1.v10_2_srt_writer import balance_two_lines
from .engine_v10_1.v10_2_release_gate import probe_mp4_g05

PRESETS={"1080p":(1920,1080),"1440p":(2560,1440),"4k":(3840,2160)}
PULSE={"idle":0,"running":1,"comm":1.5,"alarm":1.2,"fault":2,"offline":0}
HIGHLIGHTS=(
    "MQTT over TLS","RTU over TCP","EtherCAT","Profinet","Telegraf","Modbus",
    "OPC UA","RS-485","RS-232","TCP/IP","SCADA","Kafka","EMQX","MQTT",
    "VLAN","4840","8883","DB块","TLS","PLC","SFP","PoE","502","102","S7",
)
_HIGHLIGHT_SET=frozenset(HIGHLIGHTS)
_HIGHLIGHT_RE=re.compile("(?<![A-Za-z0-9])("+"|".join(map(re.escape,sorted(HIGHLIGHTS,key=len,reverse=True)))+")(?![A-Za-z0-9])")
MAX_CLIP_SECONDS=120

def smoothstep(value):
    u = max(0.0, min(1.0, value))
    return u*u*(3-2*u)


def _stage_device(base, sprite, box, state):
    """Light the surface behind a device and cache its clean plate for the entrance."""
    area = (box.x1, box.y1, box.x2, box.y2)
    plate = base.crop(area)
    glow = Image.radial_gradient("L").point(lambda v: max(0, 255-2*v)).resize(plate.size)
    light = "#194664" if state == "comm" else "#203853"
    plate.paste(light, (0, 0, *plate.size), glow)
    shadow = Image.new("L", plate.size)
    cx = box.width//2
    radius = min(sprite.width//2, box.width*2//5)
    floor = min(box.height-8, (box.height+sprite.height)//2)
    ImageDraw.Draw(shadow).ellipse((cx-radius, floor-10, cx+radius, floor+6), fill=175)
    plate.paste("#030B19", (0, 0, *plate.size), shadow.filter(ImageFilter.GaussianBlur(8)))
    base.paste(plate, area)
    return plate.convert("RGB")


def _enter_device(frame, node, phase):
    box, plate, sprite = node["_layer"]
    remaining = 1-smoothstep(phase)
    if remaining <= 0 or node["state"] in ("offline", "fault"):
        return
    scale = 1-.18*remaining
    size = tuple(max(1, round(v*scale)) for v in sprite.size)
    dev = sprite.resize(size, Image.Resampling.LANCZOS)
    x = box.cx-dev.width//2
    # Anchor near the base of the device, keeping the name and status stationary.
    y = box.cy-dev.height//2 + min((sprite.height-dev.height)//2, round(box.height*.06*remaining))
    assert_inside(Box(x,y,x+dev.width,y+dev.height), box, "moving device")
    frame.paste(plate, (box.x1,box.y1))
    frame.paste(dev, (x,y), dev)


def _receive_light(frame, node, phase):
    """Clip the moving reflection to the visible pixels of the receiving device."""
    if not 0 < phase < 1:
        return
    box, _, sprite = node["_layer"]
    width, height = sprite.size
    band = max(2, width//4)
    center = round((width+band)*phase-band/2)
    start, end = max(0, center-band//2), min(width, center+band//2)
    if end <= start:
        return
    ramp = Image.new("L", (end-start,1))
    ramp.putdata([round(58*max(0,1-2*abs(x-center)/band)**2) for x in range(start,end)])
    alpha = sprite.crop((start,0,end,height)).getchannel("A")
    mask = ImageChops.multiply(alpha, ramp.resize(alpha.size))
    x, y = box.cx-width//2+start, box.cy-height//2
    frame.paste("#8BF9FF", (x,y,x+end-start,y+height), mask)


class VideoRenderer:
    def __init__(self,assets_root,*,font_path,resolution="1080p",fps=30):
        if resolution not in PRESETS or type(fps) is not int or fps not in (24,30):
            raise ValueError("unsupported video specification")
        self.catalog=AssetCatalog(assets_root)
        self.font_path=font_path
        self.width,self.height=PRESETS[resolution]
        self.scale=self.width/1920
        self.fps=fps
        self.checked_frames=0
        self.checked_static_layouts=0

    def p(self,x):
        return round(x*self.scale)

    def box(self,b):
        return Box(*(self.p(v) for v in (b.x1,b.y1,b.x2,b.y2)))

    def prepare(self,*,title,episode_tag,nodes,subtitle,packet_label,mode="channel",mascot_id=None,background_path=None,fields=None):
        if mode not in ("channel","enterprise"):
            raise ValueError("invalid mode")
        if mode=="enterprise":
            if episode_tag: raise ValueError("enterprise mode requires neutral empty episode tag")
            assert_neutral(title,nodes,subtitle,packet_label,fields)
        ns=normalize_nodes(nodes)
        cards,links=topology(len(ns))
        # A sparse topology must leave visible space for communication, not
        # stretch two tiny devices across nearly full-width panels.
        if len(ns)==1:
            cards=[Box(700,190,1220,655)]
        elif len(ns)==2:
            cards=[Box(250,190,770,655),Box(1150,190,1670,655)]
        links=[(a.x2+12,b.x1-12,a.cy) for a,b in zip(cards,cards[1:])]
        mascot=self.catalog.resolve_mascot(mode,mascot_id)
        sub=Box(110,865,1685 if mascot else 1810,1050)
        regions={"title":Box(100,20,1530 if episode_tag else 1820,110),
                 "subtitle":sub,**{f"card_{i}":b for i,b in enumerate(cards)}}
        if episode_tag: regions["tag"]=Box(1550,20,1820,110)
        if packet_label: regions["packet"]=Box(110,685,1810,765)
        if fields: regions["fields"]=Box(110,778,1810,852)
        if mascot: regions["mascot"]=Box(1738,867,1880,1062)
        assert_regions(self.width,self.height,{k:self.box(b) for k,b in regions.items()},gap=self.p(12))
        self.checked_static_layouts+=1
        base=background(self.catalog,(self.width,self.height),mode,image_mode="RGBA",background_path=background_path)
        if mode == "channel":
            base = Image.blend(base, Image.new("RGBA", base.size, "#061224"), .48)
        d=ImageDraw.Draw(base)
        def panel(b,color):
            b=self.box(b)
            d.rounded_rectangle((b.x1,b.y1,b.x2,b.y2),radius=self.p(12),fill="#102039",outline=color,width=self.p(2))
        def centered(text,b,preferred,minimum,fill="#F0F8FF"):
            draw_aligned(d, text, self.box(b), self.font_path, self.p(preferred), self.p(minimum), fill)

        panel(regions["title"], "#284763")
        d.rounded_rectangle(tuple(map(self.p, (121, 42, 129, 88))), radius=self.p(4), fill="#36D9E9")
        centered(title, Box(145, 28, regions["title"].x2-20, 102), 48, 20)
        if episode_tag:
            panel(regions["tag"], "#574533")
            centered(episode_tag, Box(1560, 28, 1810, 102), 25, 14, "#FFC66B")
        for n,b in zip(ns,cards):
            panel(b, "#325370")
            draw_aligned(d, n["state"].upper(), self.box(Box(b.x1+36,b.y1+8,b.x2-8,b.y1+54)),
                         self.font_path, self.p(21), self.p(12), "#CEDEEE", left=True)
            device_box=Box(b.x1+12,b.y1+60,b.x2-12,b.y2-85)
            # Round the edges once. At 1440p a separately rounded width can overrun by one pixel.
            area = self.box(device_box)
            max_w, max_h = min(area.width,self.p(380)), min(area.height,self.p(300))
            info=self.catalog.resolve_device(n["device_id"],max(max_w,max_h))
            with Image.open(info["path"]) as source:
                dev=prepare_device_image(source,info,n["state"],(max_w,max_h))
                x,y=area.cx-dev.width//2,area.cy-dev.height//2
                assert_inside(Box(x,y,x+dev.width,y+dev.height),area,"device")
                plate = _stage_device(base, dev, area, n["state"])
                n["_layer"] = (area, plate, dev)
                base.alpha_composite(dev,(x,y))
            centered(n["label"],Box(b.x1+8,b.y2-80,b.x2-8,b.y2-10),37,13)
        for i,(x1,x2,y) in enumerate(links):
            active=all(n["state"] not in ("offline","fault") for n in ns[i:i+2])
            d.line((self.p(x1),self.p(y),self.p(x2),self.p(y)),fill="#06B6D4" if active else "#475569",width=self.p(4))
            if active and any(n["state"]=="comm" for n in ns[i:i+2]):
                d.polygon([(self.p(x2),self.p(y)),(self.p(x2-12),self.p(y-7)),(self.p(x2-12),self.p(y+7))],fill="#06B6D4")
        if packet_label:
            panel(regions["packet"], "#544431")
            centered(packet_label,Box(130,695,1790,755),38,15,"#FFCA77")
        if fields:
            draw_fields(d, fields, self.box(regions["fields"]), self.font_path, self.scale)
        if subtitle.strip():
            panel(sub,"#294760")
        # Render at most two protected lines. Reject rather than silently cut text.
        lines=balance_two_lines(subtitle).splitlines() if subtitle.strip() else []
        if len(lines)>2:
            raise ValueError("subtitle exceeds two lines")
        resolved_font=check_glyphs(self.font_path,subtitle)
        for size in range(self.p(42),self.p(16)-1,-2):
            font=ImageFont.truetype(resolved_font,size)
            ascent,descent=font.getmetrics()
            lh=ascent+descent+self.p(5)
            if len(lines)*lh<=self.p(sub.height-20) and all(d.textlength(line,font=font)<=self.p(sub.width-24) for line in lines):
                break
        else:
            raise ValueError("subtitle exceeds safe region")
        # Use one baseline for every highlighted run, including descenders.
        y = self.p(sub.cy) - (len(lines)-1)*lh//2
        if lines:
            top = font.getbbox(lines[0], anchor="ls")[1]
            bottom = font.getbbox(lines[-1], anchor="ls")[3]
            y -= (top + bottom)//2
        for line in lines:
            parts=[x for x in _HIGHLIGHT_RE.split(line) if x]
            widths=[d.textlength(x,font=font) for x in parts]
            if sum(widths)>self.p(sub.width-24):
                raise ValueError("highlighted subtitle exceeds safe region")
            x=self.p(sub.cx)-sum(widths)/2
            for part,w in zip(parts,widths):
                bbox=d.textbbox((x,y),part,font=font,anchor="ls")
                if part.strip():
                    assert_inside(Box(math.floor(bbox[0]),math.floor(bbox[1]),math.ceil(bbox[2]),math.ceil(bbox[3])),self.box(sub),"subtitle glyphs")
                d.text((x,y),part,font=font,fill="#F59E0B" if part in _HIGHLIGHT_SET else "#F0F8FF",anchor="ls")
                x+=w
            y+=lh
        if mascot:
            with Image.open(mascot) as source:
                m=source.convert("RGBA")
                m.thumbnail((self.p(142),self.p(195)),Image.Resampling.LANCZOS)
                base.alpha_composite(m,(self.p(1880)-m.width,self.p(1062)-m.height))
        return base.convert("RGB"),cards,links,ns

    def frame(self,prepared,t):
        base,cards,links,nodes=prepared
        if not math.isfinite(t) or t<0:
            raise ValueError("invalid frame time")
        occupied={f"card_{i}":self.box(card) for i,card in enumerate(cards)}
        frame=base.copy()
        d=ImageDraw.Draw(frame)
        for index, (card,node) in enumerate(zip(cards,nodes)):
            _enter_device(frame, node, (t-min(index*.10,.35))/.72)
            state=node["state"]
            pulse=PULSE[state]
            # Animate only the status lamp, keeping the full card edge stable.
            x, y = self.p(card.x1+20), self.p(card.y1+31)
            radius = self.p(7 + (2*math.sin(2*math.pi*pulse*t) if pulse else 0))
            d.ellipse((x-radius, y-radius, x+radius, y+radius), fill=STATES[state])
        # Offset adjacent links so a packet reaches the intermediate device first.
        cycle = max(2.1, len(links)*.85+.45)
        for i,(x1,x2,y) in enumerate(links):
            states = {n["state"] for n in nodes[i:i+2]}
            if "comm" not in states or states & {"offline","fault"}:
                continue
            elapsed = (t-.4) % cycle - i*.85
            _receive_light(frame, nodes[i+1], (elapsed-.85)/.55)
            if not 0 <= elapsed < 1.25:
                continue
            u = min(1, elapsed/.85)
            x = self.p(x1+(x2-x1)*smoothstep(u))
            cy, r = self.p(y), self.p(8)
            left = max(self.p(x1), x-self.p(min(84,(x2-x1)*.38)))
            bounds = (left-r,cy-r,x+r+1,cy+r+1)
            occupied[f"particle_{i}"] = Box(*bounds)
            original = frame.crop(bounds)
            patch = original.copy()
            ink = ImageDraw.Draw(patch)
            head = x-left+r
            for part, color in enumerate(("#168BA6","#5ADAD8","#FFE2A1")):
                a = r+(head-r)*part//3
                b = r+(head-r)*(part+1)//3
                ink.line((a,r,b,r),fill=color,width=self.p(5+part))
            ink.ellipse((head-r,0,head+r,2*r),fill="#FFB238")
            ink.ellipse((head-r//2,r//2,head+r//2,r+r//2),fill="#FFF2CA")
            alpha = smoothstep(elapsed/.14)*smoothstep((1.05-elapsed)/.2)
            frame.paste(Image.blend(original,patch,alpha),bounds[:2])
            # A short pulse at the sending and receiving ports follows the packet.
            for edge, delay in ((cards[i].x2,0), (cards[i+1].x1,.78)):
                phase = (elapsed-delay)/.44
                if 0 < phase < 1:
                    length = self.p(48*math.sin(math.pi*phase))
                    d.line((self.p(edge),cy-length,self.p(edge),cy+length),
                           fill="#67F3ED",width=self.p(5))
        assert_regions(self.width,self.height,occupied)
        self.checked_frames+=1
        return frame

    def render_frame(self,out_png,**kwargs):
        path=Path(out_png)
        path.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=path.parent) as td:
            staged=Path(td)/"frame.png"
            self.frame(self.prepare(**kwargs),1.2).save(staged,"PNG")
            os.link(staged,path)
        return {"path":str(path),"size":(self.width,self.height)}

    def render_clip(self,out_mp4,duration_s,*,timeout_s=300,**kwargs):
        if not math.isfinite(duration_s) or not 0<duration_s<=MAX_CLIP_SECONDS or not math.isfinite(timeout_s) or not 0<timeout_s<=900:
            raise ValueError("invalid duration or timeout")
        count=round(duration_s*self.fps)
        if count<1:
            raise ValueError("clip shorter than one frame")
        prepared=self.prepare(**kwargs)
        return self.encode_frames(out_mp4,count,lambda i:self.frame(prepared,i/self.fps),timeout_s=timeout_s)

    def encode_frames(self,out_mp4,count,frame_at,*,timeout_s=300):
        if type(count) is not int or not 1<=count<=MAX_CLIP_SECONDS*self.fps or not math.isfinite(timeout_s) or not 0<timeout_s<=900:
            raise ValueError("invalid frame count or timeout")
        path=Path(out_mp4)
        if path.exists() or path.is_symlink():
            raise FileExistsError(path)
        path.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=path.parent) as td, tempfile.TemporaryFile() as err:
            staged=Path(td)/"clip.mp4"
            cmd=["ffmpeg","-nostdin","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{self.width}x{self.height}","-r",str(self.fps),"-i","-","-an","-c:v","libx264","-threads","4","-pix_fmt","yuv420p","-preset","fast","-crf","17","-movflags","+faststart",str(staged)]
            proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=err)
            expired=threading.Event()
            def terminate():
                expired.set()
                if proc.poll() is None: proc.kill()
            timer=threading.Timer(timeout_s,terminate)
            timer.start()
            try:
                for index in range(count):
                    image=frame_at(index)
                    if image.mode!="RGB" or image.size!=(self.width,self.height):
                        raise ValueError("invalid source frame")
                    proc.stdin.write(image.tobytes())
                proc.stdin.close()
                if proc.wait()!=0 or expired.is_set():
                    err.seek(0,os.SEEK_END)
                    err.seek(max(0,err.tell()-2000))
                    raise RuntimeError("encoder failed: "+err.read().decode(errors="replace"))
            finally:
                timer.cancel()
                if proc.poll() is None: proc.kill()
                proc.wait()
                if proc.stdin and not proc.stdin.closed: proc.stdin.close()
            gate=probe_mp4_g05(str(staged),width=self.width,height=self.height,fps=self.fps,duration_s=count/self.fps,has_audio=False)
            if gate["status"]!="PASS":
                raise ValueError(f"clip failed G05: {gate}")
            os.link(staged,path)
        return {"path":str(path),"frames":count,"fps":self.fps,"size":(self.width,self.height),"delivery_mode":"silent_srt","g05":gate}
