"""Measured text placement and bounded horizontal layouts for reusable scenes."""

from functools import lru_cache
from PIL import Image, ImageDraw

def fit_font(draw,text,get_font,max_width,max_height,preferred=46,minimum=24,stroke=0):
    return _fit_font(text,get_font,max_width,max_height,preferred,minimum,stroke)

@lru_cache(maxsize=1024)
def _fit_font(text,get_font,max_width,max_height,preferred,minimum,stroke):
    draw=ImageDraw.Draw(Image.new('RGB',(1,1)))
    if not isinstance(text,str) or not text.strip() or '\n' in text or '\r' in text:
        raise ValueError('expected nonempty single-line text')
    for size in range(preferred,minimum-1,-2):
        font=get_font(size)
        box=draw.textbbox((0,0),text,font=font,stroke_width=stroke)
        if box[2]-box[0]<=max_width and box[3]-box[1]<=max_height:
            return font,box
    raise ValueError(f'text exceeds safe rectangle: {text[:80]}')

def centered_text(draw, rect, text, get_font, fill, preferred=46, minimum=24, stroke=0):
    x1,y1,x2,y2=rect
    font,b=fit_font(draw,text,get_font,x2-x1,y2-y1,preferred,minimum,stroke)
    draw.text(((x1+x2-b[2]-b[0])/2,(y1+y2-b[3]-b[1])/2),text,font=font,fill=fill,stroke_width=stroke,stroke_fill=(7,12,22))

def cells(left,right,count,gap=24):
    if type(count) is not int or count<1 or gap<0 or right-left <= gap*(count-1):
        raise ValueError('invalid horizontal layout')
    width=(right-left-gap*(count-1))/count
    return [(round(left+i*(width+gap)),round(left+i*(width+gap)+width)) for i in range(count)]
