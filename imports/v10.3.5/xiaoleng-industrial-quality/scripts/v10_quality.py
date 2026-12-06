"""V10.3.5 runtime validation and portable delivery helpers."""
import hashlib, json, math, subprocess
from pathlib import Path
from fontTools.ttLib import TTFont
from functools import lru_cache

PROFILES={'fast':(3,4,25,30),'standard':(4,5,34,44),'deep':(6,9,60,120)}
KINDS={'plc','meter','sensor','vfd','bridge','hmi','cloud','db','pc','mobile'}
@lru_cache(maxsize=8)
def cmap(path,index):
    with TTFont(path,fontNumber=index,lazy=True) as f:
        return frozenset(f.getBestCmap())

def missing_glyphs(text,font):
    chars=cmap(str(font.path),font.index)
    return sorted({c for c in text if not c.isspace() and ord(c) not in chars})

def media_info(path):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))

def verify_video(path,width,height,fps,duration,has_audio):
    info=media_info(path); streams=info['streams']; vs=[s for s in streams if s['codec_type']=='video' and not s.get('disposition',{}).get('attached_pic')]; aud=[s for s in streams if s['codec_type']=='audio']
    if len(vs)!=1: raise ValueError('Expected exactly one primary video stream')
    v=vs[0]; a,b=map(int,v['avg_frame_rate'].split('/'))
    if (v['width'],v['height'],v['codec_name'],v['pix_fmt'])!=(width,height,'h264','yuv420p') or a/b!=fps or bool(aud)!=has_audio: raise ValueError('Unexpected media specification')
    if abs(float(v['duration'])-duration)>1/fps+0.005: raise ValueError('Video duration mismatch')
    if aud and abs(float(aud[0]['duration'])-float(v['duration']))>1/fps+0.01: raise ValueError('Audio duration mismatch')
    result=subprocess.run(['ffmpeg','-hide_banner','-nostats','-v','info','-xerror','-i',str(path),'-map','0:v:0','-map','0:a?','-vf','blackdetect=d=0.20:pix_th=0.10:pic_th=0.98','-f','null','-'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,text=True)
    if 'black_start:' in result.stderr: raise ValueError('unexpected black segment >= 0.20 seconds')
    return {'width':width,'height':height,'fps':fps,'duration':float(v['duration']),'audio':bool(aud),'decode':'passed','black_screen':'passed'}

def hashes(root):
    return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.rglob('*')) if p.is_file() and p.name!='sha256.json' and p.suffix!='.zip'}
