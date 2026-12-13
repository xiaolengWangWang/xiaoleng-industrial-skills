"""Require actual configured font and verify glyph coverage instead of silent fallback."""
from functools import lru_cache
from pathlib import Path
from PIL import ImageFont
from fontTools.ttLib import TTFont

@lru_cache(maxsize=16)
def cmap(path,index):
    with TTFont(path,fontNumber=index,lazy=True) as font:
        return frozenset(font.getBestCmap() or {})

def check_glyphs(path,text,index=0):
    resolved=str(Path(path).resolve(strict=True))
    covered=cmap(resolved,index)
    missing=sorted({ch for ch in text if not ch.isspace() and ord(ch) not in covered})
    if missing:
        raise ValueError(f"missing glyphs: {missing}")
    return resolved

def font_for(path,size,text,index=0):
    resolved=check_glyphs(path,text,index)
    if type(size) is not int or size<1:
        raise ValueError("invalid font size")
    return ImageFont.truetype(resolved,size,index=index)

def fit_text(draw,text,box,font_path,preferred=40,minimum=20,index=0):
    """Wrap losslessly and reject overflow. Return font, lines, measured height."""
    if not isinstance(text,str) or not text.strip():
        raise ValueError("text is required")
    resolved=check_glyphs(font_path,text,index)
    for size in range(preferred,minimum-1,-2):
        if type(size) is not int or size<1:
            raise ValueError("invalid font size")
        font=ImageFont.truetype(resolved,size,index=index)
        lines=[]
        for paragraph in text.split("\n"):
            # Most labels fit as-is. Avoid measuring every growing prefix.
            if draw.textlength(paragraph, font=font) <= box.width:
                lines.append(paragraph)
                continue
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


def draw_aligned(draw, text, box, font_path, preferred, minimum, fill="#F0F8FF", *, left=False):
    """Center the visible ink vertically, including mixed Latin and CJK lines."""
    font, lines, step = fit_text(draw, text, box, font_path, preferred, minimum)
    bounds = [draw.textbbox((0, i * step), line, font=font, anchor="ls")
              for i, line in enumerate(lines)]
    baseline = box.cy - (min(b[1] for b in bounds) + max(b[3] for b in bounds)) // 2
    for i, (line, (x1, _, x2, _)) in enumerate(zip(lines, bounds)):
        x = box.x1 - x1 if left else box.cx - (x1 + x2) // 2
        draw.text((x, baseline + i * step), line, font=font, fill=fill, anchor="ls")
