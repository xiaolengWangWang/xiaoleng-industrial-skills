"""Enterprise channel-brand guard. Vendor trademarks in technical assets still require visual review."""
import unicodedata
from PIL import Image,ImageDraw,ImageOps
from .assets import DEFAULT_BACKGROUND,PORTRAIT_BACKGROUND

FORBIDDEN=("小冷","xiaoleng","小课堂","实战分享","关注我","点赞关注","关注本频道","订阅本频道")
def normalized(text):
    return "".join(ch for ch in unicodedata.normalize("NFKC",text).casefold() if ch.isalnum())

def assert_neutral(*values):
    def walk(value):
        if isinstance(value,str):
            text=normalized(value)
            if any(normalized(word) in text for word in FORBIDDEN):
                raise ValueError("enterprise channel branding detected")
        elif isinstance(value,dict):
            for child in value.values():walk(child)
        elif isinstance(value,(list,tuple)):
            for child in value:walk(child)
    for v in values:walk(v)

def background(catalog,size,mode,*,image_mode="RGB",background_path=None):
    if mode not in ("enterprise","channel"):raise ValueError("invalid mode")
    if mode=="enterprise":
        # New neutral grid: no inherited channel artwork, watermark or metadata.
        im=Image.new("RGB",size,"#0A1222")
        draw=ImageDraw.Draw(im)
        step=max(24,size[0]//32)
        for x in range(0,size[0],step):draw.line((x,0,x,size[1]),fill="#122039",width=1)
        for y in range(0,size[1],step):draw.line((0,y,size[0],y),fill="#122039",width=1)
        return im.convert(image_mode)
    chosen=background_path
    if chosen is None:
        chosen=PORTRAIT_BACKGROUND if size[1]>size[0] and catalog.has_background(PORTRAIT_BACKGROUND) else DEFAULT_BACKGROUND
    with Image.open(catalog.resolve_background(chosen)) as source:
        return ImageOps.fit(source.convert(image_mode),size,method=Image.Resampling.LANCZOS,centering=(0.5,0.5))
