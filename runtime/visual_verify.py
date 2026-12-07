"""Bounded all-frame decoded comparison against the actual encoder input.

This is a coarse RGB fidelity check, not OCR, semantic validation, or
proof that a reviewer saw the correct engineering content.
"""
import subprocess
import tempfile
from pathlib import Path
from PIL import Image

WIDTH,HEIGHT=96,54
FRAME_BYTES=WIDTH*HEIGHT*3
REFERENCE_FORMAT="rgb24-96x54-v1"
MAX_FRAMES=3600
MAX_MEAN=8.0
MAX_SUBTITLE_MEAN=10.0
MAX_LARGE_ERROR_RATIO=.05
# Reject severe localized corruption even if the whole-frame average is low.
TILE_WIDTH,TILE_HEIGHT=8,6
MAX_TILE_MEAN=100.0

def frame_reference(image):
    if image.mode!="RGB":
        raise ValueError("RGB encoder input required")
    return image.resize((WIDTH,HEIGHT),Image.Resampling.BOX).tobytes()

def _frame_differences(expected,actual):
    if len(expected)!=FRAME_BYTES or len(actual)!=FRAME_BYTES:
        raise ValueError("invalid reference frame size")
    # Worst channel per pixel: equal luminance does not imply equal state color.
    differences=[max(abs(expected[i]-actual[i]),abs(expected[i+1]-actual[i+1]),abs(expected[i+2]-actual[i+2]))
                 for i in range(0,FRAME_BYTES,3)]
    return differences

def _global_metrics(differences):
    subtitle=differences[43*WIDTH:]
    return (sum(differences)/(WIDTH*HEIGHT),sum(subtitle)/len(subtitle),
            sum(d>40 for d in differences)/(WIDTH*HEIGHT))

def compare_frame(expected,actual):
    return _global_metrics(_frame_differences(expected,actual))

def _max_tile_mean(differences):
    # Half-tile overlap reduces the chance that corruption straddles tile edges.
    worst=0
    for y in range(0,HEIGHT-TILE_HEIGHT+1,TILE_HEIGHT//2):
        for x in range(0,WIDTH-TILE_WIDTH+1,TILE_WIDTH//2):
            total=sum(sum(differences[row*WIDTH+x:row*WIDTH+x+TILE_WIDTH])
                      for row in range(y,y+TILE_HEIGHT))
            worst=max(worst,total)
    return worst/(TILE_WIDTH*TILE_HEIGHT)

def verify_decoded_frames(mp4,reference,count,*,timeout_s=180):
    if type(count) is not int or not 1<=count<=MAX_FRAMES:
        raise ValueError("invalid expected frame count")
    reference=Path(reference)
    if reference.is_symlink() or not reference.is_file() or reference.stat().st_size!=count*FRAME_BYTES:
        raise ValueError("missing or invalid frame reference")
    # Decode no more than count+1 frames; the extra frame detects unexpected tails.
    # A temporary file bounds memory use; no pipe stderr deadlock.
    with tempfile.TemporaryFile() as decoded:
        subprocess.run(["ffmpeg","-nostdin","-v","error","-xerror","-threads","4","-i",str(mp4),"-map","0:v:0",
                        "-an","-vf",f"scale={WIDTH}:{HEIGHT}:flags=area,format=rgb24",
                        "-fps_mode","passthrough","-frames:v",str(count+1),"-f","rawvideo","-pix_fmt","rgb24","-"],
                        stdout=decoded,stderr=subprocess.PIPE,check=True,timeout=timeout_s)
        if decoded.tell()!=count*FRAME_BYTES:
            raise ValueError("decoded frame count differs from reference")
        decoded.seek(0)
        worst=[0.,0.,0.,0.]
        with reference.open("rb") as expected:
            for i in range(count):
                differences=_frame_differences(expected.read(FRAME_BYTES),decoded.read(FRAME_BYTES))
                errors=(*_global_metrics(differences),_max_tile_mean(differences))
                worst=[max(a,b) for a,b in zip(worst,errors)]
                if errors[0]>MAX_MEAN or errors[1]>MAX_SUBTITLE_MEAN or errors[2]>MAX_LARGE_ERROR_RATIO or errors[3]>MAX_TILE_MEAN:
                    raise ValueError(f"decoded visual mismatch at frame {i}: {errors}")
    return {"status":"PASS","frames_compared":count,"sample_size":[WIDTH,HEIGHT],
            "max_mean_rgb_error":round(worst[0],4),"max_subtitle_region_mean_error":round(worst[1],4),
            "max_large_error_ratio":round(worst[2],6),
            "max_local_tile_mean_rgb_error":round(worst[3],4),
            "method":"all-frame downsampled RGB fidelity; not OCR or human acceptance"}
