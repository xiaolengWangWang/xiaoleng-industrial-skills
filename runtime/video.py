"""Native-resolution topology frame and clip renderer using the shared safe layout."""
import math
import os
import subprocess
import tempfile
import threading
from pathlib import Path
from PIL import Image,ImageDraw
from .assets import AssetCatalog
from .branding import assert_neutral,background
from .fonts import font_for,draw_fitted,fit_text
from .layout import Box,topology,assert_regions,assert_inside
from .poster import normalize_nodes,STATES
from .engine_v10_1.v10_2_srt_writer import balance_two_lines
from .engine_v10_1.v10_2_release_gate import probe_mp4_g05

PRESETS={"1080p":(1920,1080),"1440p":(2560,1440),"4k":(3840,2160)}
PULSE={"idle":0,"running":1,"comm":1.5,"alarm":1.2,"fault":2,"offline":0}
HIGHLIGHTS=("MQTT over TLS","RTU over TCP","Modbus","Telegraf","MQTT","EMQX","Kafka","SCADA","VLAN","TLS","PLC","502","8883")
MAX_CLIP_SECONDS=120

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

    def prepare(self,*,title,episode_tag,nodes,subtitle,packet_label,mode="channel",mascot_id=None):
        if mode not in ("channel","enterprise"):
            raise ValueError("invalid mode")
        if mode=="enterprise":
            if episode_tag: raise ValueError("enterprise mode requires neutral empty episode tag")
            assert_neutral(title,nodes,subtitle,packet_label)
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
        if mascot: regions["mascot"]=Box(1738,867,1880,1062)
        assert_regions(self.width,self.height,{k:self.box(b) for k,b in regions.items()},gap=self.p(12))
        self.checked_static_layouts+=1
        base=background(self.catalog,(self.width,self.height),mode,image_mode="RGBA")
        d=ImageDraw.Draw(base)
        def panel(b,color):
            b=self.box(b)
            d.rounded_rectangle((b.x1,b.y1,b.x2,b.y2),radius=self.p(12),fill="#102039",outline=color,width=self.p(2))
        def centered(text,b,preferred,minimum,fill="#F0F8FF"):
            b=self.box(b)
            font,lines,lh=fit_text(d,text,b,self.font_path,self.p(preferred),self.p(minimum))
            y=b.cy-len(lines)*lh//2
            for line in lines:
                x=b.cx-d.textlength(line,font=font)/2
                d.text((x,y),line,font=font,fill=fill,anchor="lt")
                y+=lh
        panel(Box(100,20,1530 if episode_tag else 1820,110),"#06B6D4")
        centered(title,Box(120,32,1510 if episode_tag else 1800,100),42,20)
        if episode_tag:
            panel(Box(1550,20,1820,110),"#F59E0B")
            draw_fitted(d,episode_tag,self.box(Box(1560,32,1810,100)),self.font_path,self.p(22),self.p(14))
        for n,b in zip(ns,cards):
            panel(b,STATES[n["state"]])
            draw_fitted(d,n["state"].upper(),self.box(Box(b.x1+8,b.y1+12,b.x2-8,b.y1+55)),self.font_path,self.p(19),self.p(12),STATES[n["state"]])
            device_box=Box(b.x1+12,b.y1+60,b.x2-12,b.y2-85)
            size=self.p(min(device_box.width,device_box.height,300))
            info=self.catalog.resolve_device(n["device_id"],size)
            with Image.open(info["path"]) as source:
                dev=source.convert("RGBA")
                if n["state"]=="offline":
                    from PIL import ImageEnhance
                    dev=ImageEnhance.Color(dev).enhance(.15)
                    dev.putalpha(dev.getchannel("A").point(lambda v:round(v*.65)))
                # Crop only transparent padding of verified HD images. Keep
                # legacy assets under their existing no-upscale guard.
                if info["resolution_tier"]=="hd_1024":
                    bounds=dev.getchannel("A").getbbox()
                    if bounds is None: raise ValueError("empty device alpha")
                    dev=dev.crop(bounds)
                dev.thumbnail((info["render_px"],info["render_px"]),Image.Resampling.LANCZOS)
                x,y=self.p(device_box.cx)-dev.width//2,self.p(device_box.cy)-dev.height//2
                assert_inside(Box(x,y,x+dev.width,y+dev.height),self.box(device_box),"device")
                base.alpha_composite(dev,(x,y))
            centered(n["label"],Box(b.x1+8,b.y2-80,b.x2-8,b.y2-10),32,13)
        for i,(x1,x2,y) in enumerate(links):
            active=all(n["state"] not in ("offline","fault") for n in ns[i:i+2])
            d.line((self.p(x1),self.p(y),self.p(x2),self.p(y)),fill="#06B6D4" if active else "#475569",width=self.p(4))
            if active and any(n["state"]=="comm" for n in ns[i:i+2]):
                d.polygon([(self.p(x2),self.p(y)),(self.p(x2-12),self.p(y-7)),(self.p(x2-12),self.p(y+7))],fill="#06B6D4")
        if packet_label:
            panel(Box(110,685,1810,765),"#F59E0B")
            centered(packet_label,Box(130,695,1790,755),34,15)
        panel(sub,"#38BDF8")
        # Render at most two protected lines. Reject rather than silently cut text.
        lines=balance_two_lines(subtitle).splitlines() if subtitle.strip() else []
        if len(lines)>2:
            raise ValueError("subtitle exceeds two lines")
        import re
        pattern=re.compile("("+"|".join(map(re.escape,sorted(HIGHLIGHTS,key=len,reverse=True)))+")")
        for size in range(self.p(36),self.p(16)-1,-2):
            font=font_for(self.font_path,size,subtitle)
            ascent,descent=font.getmetrics()
            lh=ascent+descent+self.p(5)
            if len(lines)*lh<=self.p(sub.height-20) and all(d.textlength(line,font=font)<=self.p(sub.width-24) for line in lines):
                break
        else:
            raise ValueError("subtitle exceeds safe region")
        y=self.p(sub.cy)-len(lines)*lh//2
        for line in lines:
            parts=[x for x in pattern.split(line) if x]
            widths=[d.textlength(x,font=font) for x in parts]
            if sum(widths)>self.p(sub.width-24):
                raise ValueError("highlighted subtitle exceeds safe region")
            x=self.p(sub.cx)-sum(widths)/2
            for part,w in zip(parts,widths):
                bbox=d.textbbox((x,y),part,font=font,anchor="lt")
                if part.strip():
                    assert_inside(Box(math.floor(bbox[0]),math.floor(bbox[1]),math.ceil(bbox[2]),math.ceil(bbox[3])),self.box(sub),"subtitle glyphs")
                d.text((x,y),part,font=font,fill="#F59E0B" if part in HIGHLIGHTS else "#F0F8FF",anchor="lt")
                x+=w
            y+=lh
        if mascot:
            with Image.open(mascot) as source:
                m=source.convert("RGBA")
                m.thumbnail((self.p(142),self.p(195)),Image.Resampling.LANCZOS)
                base.alpha_composite(m,(self.p(1880)-m.width,self.p(1062)-m.height))
        return base,cards,links,ns

    def frame(self,prepared,t):
        base,cards,links,nodes=prepared
        if not math.isfinite(t) or t<0:
            raise ValueError("invalid frame time")
        occupied={f"card_{i}":self.box(card) for i,card in enumerate(cards)}
        frame=base.copy()
        d=ImageDraw.Draw(frame)
        for card,node in zip(cards,nodes):
            b=self.box(card)
            state=node["state"]
            pulse=PULSE[state]
            thickness=self.p(2+((1+math.sin(2*math.pi*pulse*t))*1.5 if pulse else 0))
            d.rounded_rectangle((b.x1,b.y1,b.x2,b.y2),radius=self.p(12),outline=STATES[state],width=max(1,thickness))
        u=(t*.75)%1
        progress=4*u**3 if u<.5 else 1-(-2*u+2)**3/2
        alpha=max(0,min(1,u/.14,(1-u)/.14))
        for i,(x1,x2,y) in enumerate(links):
            # An offline/fault node cannot imply a successful communication exchange.
            if any(n["state"] in ("offline","fault") for n in nodes[i:i+2]):
                continue
            if not any(n["state"]=="comm" for n in nodes[i:i+2]):
                continue
            x=self.p(x1+(x2-x1)*progress)
            r=max(1,self.p(6))
            if alpha>0:
                # Blend a bounded local patch, rather than drawing an opaque dot at alpha=0.
                bounds=(x-r,self.p(y)-r,x+r+1,self.p(y)+r+1)
                occupied[f"particle_{i}"]=Box(*bounds)
                original=frame.crop(bounds)
                colored=original.copy()
                ImageDraw.Draw(colored).ellipse((0,0,2*r,2*r),fill="#F59E0B")
                frame.paste(Image.blend(original,colored,alpha),bounds[:2])
        assert_regions(self.width,self.height,occupied)
        self.checked_frames+=1
        return frame.convert("RGB")

    def render_frame(self,out_png,**kwargs):
        path=Path(out_png)
        path.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=path.parent) as td:
            staged=Path(td)/"frame.png"
            self.frame(self.prepare(**kwargs),0).save(staged,"PNG")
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
            cmd=["ffmpeg","-nostdin","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{self.width}x{self.height}","-r",str(self.fps),"-i","-","-an","-c:v","libx264","-threads","4","-pix_fmt","yuv420p","-preset","fast","-movflags","+faststart",str(staged)]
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
