"""Shared geometry for static frames, clips and posters."""
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class Box:
    x1: int
    y1: int
    x2: int
    y2: int
    @property
    def width(self): return self.x2-self.x1
    @property
    def height(self): return self.y2-self.y1
    @property
    def cx(self): return (self.x1+self.x2)//2
    @property
    def cy(self): return (self.y1+self.y2)//2

def grid(area, count, cols, gap=24, min_width=100, min_height=100):
    if type(count) is not int or not 1<=count<=64 or type(cols) is not int or not 1<=cols<=count:
        raise ValueError("invalid node count or columns")
    rows = math.ceil(count/cols)
    width = (area.width-(cols-1)*gap)//cols
    height = (area.height-(rows-1)*gap)//rows
    if width<min_width or height<min_height:
        raise ValueError("layout does not fit; split the scene")
    boxes = []
    for i in range(count):
        col,row=i%cols,i//cols
        x,y=area.x1+col*(width+gap),area.y1+row*(height+gap)
        boxes.append(Box(x,y,x+width,y+height))
    return boxes

def topology(count):
    """A single ordered row; reserve enough room for forward connectors."""
    if type(count) is not int or not 1<=count<=8:
        raise ValueError("topology supports 1–8 nodes per shot; split larger scenes")
    cards=grid(Box(110,255,1810,635),count,count,gap=54,min_width=110,min_height=100)
    links=[(a.x2+12,b.x1-12,a.cy) for a,b in zip(cards,cards[1:])]
    if any(x1>=x2 for x1,x2,_ in links):
        raise ValueError("invalid forward link")
    return cards,links

def poster_regions(width,height):
    if (width,height) not in ((3840,2160),(2160,3840),(2160,2160)):
        raise ValueError("unsupported poster size")
    pad=100
    header=Box(pad,pad,width-pad,410)
    footer=Box(pad,height-340,width-pad,height-pad)
    if width>height:
        middle=width//2
        devices=Box(pad,header.y2+40,middle-30,footer.y1-40)
        points=Box(middle+30,header.y2+40,width-pad,footer.y1-40)
    else:
        middle=(header.y2+footer.y1)//2
        devices=Box(pad,header.y2+35,width-pad,middle-20)
        points=Box(pad,middle+20,width-pad,footer.y1-35)
    return {"header":header,"devices":devices,"points":points,"footer":footer}

def assert_regions(width,height,regions,*,gap=0):
    """Validate independent occupied regions; intentional parent/child overlap excluded by caller."""
    if type(gap) is not int or gap<0:
        raise ValueError("invalid gap")
    items=list(regions.items())
    for name,b in items:
        if not (0<=b.x1<b.x2<=width and 0<=b.y1<b.y2<=height):
            raise ValueError(f"out of bounds: {name}")
    for i,(name,a) in enumerate(items):
        for other,b in items[i+1:]:
            if not (a.x2+gap<=b.x1 or b.x2+gap<=a.x1 or a.y2+gap<=b.y1 or b.y2+gap<=a.y1):
                raise ValueError(f"collision: {name}/{other}")

def assert_inside(child,parent,name):
    if not (parent.x1<=child.x1<child.x2<=parent.x2 and parent.y1<=child.y1<child.y2<=parent.y2):
        raise ValueError(f"content outside region: {name}")
