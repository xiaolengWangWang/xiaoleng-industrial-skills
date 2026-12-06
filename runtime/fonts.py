"""Require actual configured font and verify glyph coverage instead of silent fallback."""
from functools import lru_cache
from pathlib import Path
from PIL import ImageFont
from fontTools.ttLib import TTFont

@lru_cache(maxsize=16)
def cmap(path,index):
    with TTFont(path,fontNumber=index,lazy=True) as font:
        return frozenset(font.getBestCmap() or {})

def font_for(path,size,text,index=0):
    path=str(Path(path).resolve(strict=True))
    if type(size) is not int or size<1:
        raise ValueError("invalid font size")
    missing=sorted({ch for ch in text if not ch.isspace() and ord(ch) not in cmap(path,index)})
    if missing:
        raise ValueError(f"missing glyphs: {missing}")
    return ImageFont.truetype(path,size,index=index)

def fit_text(draw,text,box,font_path,preferred=40,minimum=20,index=0):
    """Wrap losslessly and reject overflow. Return font, lines, measured height."""
    if not isinstance(text,str) or not text.strip():
        raise ValueError("text is required")
    for size in range(preferred,minimum-1,-2):
        font=font_for(font_path,size,text,index)
        lines=[]
        for paragraph in text.split("\n"):
            line=""
            for ch in paragraph:
                candidate=line+ch
                if draw.textlength(candidate,font=font)>box.width:
                    if not line:
                        break
                    lines.append(line)
                    line=ch
                else:
                    line=candidate
            else:
                lines.append(line)
                continue
            break
        else:
            if "".join(lines)!="".join(text.split("\n")):
                continue
            asc,desc=font.getmetrics()
            line_h=asc+desc+4
            if len(lines)*line_h<=box.height and all(draw.textlength(line,font=font)<=box.width for line in lines):
                return font,lines,line_h
    raise ValueError("text does not fit; split content, never truncate")

def draw_fitted(draw,text,box,font_path,preferred=40,minimum=20,fill="#F0F8FF"):
    font,lines,line_h=fit_text(draw,text,box,font_path,preferred,minimum)
    for i,line in enumerate(lines):
        draw.text((box.x1,box.y1+i*line_h),line,font=font,fill=fill,anchor="lt")
    return lines
