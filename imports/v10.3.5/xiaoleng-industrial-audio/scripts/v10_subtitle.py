#!/usr/bin/env python3
"""
v10_subtitle.py — V10.3.5 Safe-Zone Word-Boundary Dynamic Karaoke Subtitle Renderer.
Features:
  - Digit/ASCII word-boundary keyword guard (prevents '01' from splitting '40001')
  - Unified layout_karaoke_subtitle() shared by BOTH v10_audit pre-check and frame renderer (fixes A10)
  - Stroke-aware width & height bounds verification (no silent truncation beyond 2 lines)
  - Estimated per-token dynamic karaoke highlight + smooth snapped progress bar
  - Strictly hidden during SRT inter-cue silent gaps (1:1 timeline match)
"""

import re
from functools import lru_cache
from PIL import Image, ImageDraw

CYAN = (0, 234, 255)
AMBER = (255, 180, 20)
WHITE = (250, 252, 255)
DIM_WHITE = (182, 198, 220)
OUTLINE = (7, 12, 22)
STROKE_W = 3
# Offline deterministic lexicon; not a general Chinese morphological analyzer.
PROTECTED_TERMS = frozenset("响应 请求 应答 超时 轮询 主站 从站 站号 串行 通信 协议 工业 设备 变频器 热量表 温度仪表 采集网关 数据区 逻辑数据区 输入寄存器 保持寄存器 离散输入 功能码 寄存器 线圈 读写 只读 位宽 十六位 下一站 字节 校验 广播 终端电阻 数据交换 数据采集 消费者组 分区 偏移量 连接 反馈 状态 设定值 开放规范".split())
TERM_PATTERN = "|".join(map(re.escape,sorted(PROTECTED_TERMS,key=lambda x:(-len(x),x))))



def tokenize_caption(caption: str, kw_amber=None, kw_cyan=None):
    kw_a = list(kw_amber or ["小冷"])
    kw_c = list(kw_cyan or ["点赞关注"])
    all_kws = sorted(set(kw_a + kw_c), key=lambda x:(-len(x),x))
    if all_kws:
        pat = "|".join(
            (r"(?<![A-Za-z0-9])" + re.escape(k) + r"(?![A-Za-z0-9])")
            if re.fullmatch(r"[A-Za-z0-9]+", k)
            else re.escape(k)
            for k in all_kws
        )
        parts = [p for p in re.split("(" + pat + ")", caption) if p]
    else:
        parts = [caption]

    tokens = []
    for p in parts:
        base_col = AMBER if p in kw_a else (CYAN if p in kw_c else WHITE)
        if p in kw_a or p in kw_c:
            tokens.append((p, base_col, True))
        else:
            for tk in re.findall(TERM_PATTERN+r"|[A-Za-z0-9_.+-]+|[\u4e00-\u9fff]|[^\sA-Za-z0-9\u4e00-\u9fff]+|\s+", p):
                tokens.append((tk, base_col, False))
    return tokens


def _token_width(draw, tk, font):
    bb = draw.textbbox((0, 0), tk, font=font, stroke_width=STROKE_W)
    return max(0, bb[2] - bb[0])


def _wrap_tokens(draw, tokens, font, max_w):
    lines = []
    cur = []
    cur_w = 0
    for tk, col, is_kw in tokens:
        tw = _token_width(draw, tk, font)
        if cur and cur_w + tw > max_w:
            lines.append((cur, cur_w))
            cur = [(tk, col, is_kw, tw)]
            cur_w = tw
        else:
            cur.append((tk, col, is_kw, tw))
            cur_w += tw
    if cur:
        lines.append((cur, cur_w))
    # Balance two-line subtitles without dropping or splitting tokens. Avoid
    # starting a line with closing punctuation or ending one with opening marks.
    if len(lines) == 2:
        flat=[tok for line,_ in lines for tok in line]
        total=sum(tok[3] for tok in flat); acc=0; candidates=[]
        for i in range(1,len(flat)):
            acc+=flat[i-1][3]
            left=''.join(tok[0] for tok in flat[:i]).rstrip()
            right=''.join(tok[0] for tok in flat[i:]).lstrip()
            if not left or not right or right[0] in '，。！？、：；）】》”’!?.,:;)]' or left[-1] in '（【《“‘([': continue
            if acc<=max_w and total-acc<=max_w:
                candidates.append((0 if left[-1] in "，。！？、：；!?.,:;" else 1,abs(total-2*acc),i,acc))
        if candidates:
            _,_,i,acc=min(candidates)
            lines=[(flat[:i],acc),(flat[i:],total-acc)]
    if len(lines)>1 and any(
        (not "".join(t[0] for t in line).strip()) or
        "".join(t[0] for t in line).lstrip()[0] in "，。！？、：；）】》”’!?.,:;)]" or
        "".join(t[0] for t in line).rstrip()[-1] in "（【《“‘(["
        for line,_ in lines):
        return lines + [([],max_w+1)]  # retry smaller font, never render illegal break
    return lines


def layout_karaoke_subtitle(draw, caption: str, get_font, kw_amber=None, kw_cyan=None,
                            max_w: int = 1660, y_box1: int = 884, y_box2: int = 1024):
    return _layout_cached(caption,get_font,tuple(kw_amber or ()),tuple(kw_cyan or ()),max_w,y_box1,y_box2)

@lru_cache(maxsize=256)
def _layout_cached(caption,get_font,kw_amber,kw_cyan,max_w,y_box1,y_box2):
    draw=None
    """
    Shared deterministic subtitle layout used by BOTH v10_audit pre-check and draw_karaoke_subtitle().
    Returns dict with font, font_size, lines, line_h, gap_y, block_h, max_line_w, fits_box, overflow_lines.
    """
    if draw is None:
        draw = ImageDraw.Draw(Image.new("RGB", (16, 16)))
    tokens = tokenize_caption(caption, kw_amber=kw_amber, kw_cyan=kw_cyan)
    box_h = y_box2-y_box1-24
    for fsize in range(44,29,-2):
        f=get_font(fsize)
        lines=_wrap_tokens(draw,tokens,f,max_w)
        boxes=[draw.textbbox((0,0),tk,font=f,stroke_width=STROKE_W) for tk,_,_ in tokens]
        top=min((b[1] for b in boxes),default=0)
        bottom=max((b[3] for b in boxes),default=0)
        line_h=bottom-top
        gap_y=6 if len(lines)>1 else 0
        block_h=len(lines)*line_h+max(0,len(lines)-1)*gap_y
        max_line_w=max((lw for _,lw in lines),default=0)
        overflow_lines=max(0,len(lines)-2)
        fits_box=bool(tokens) and overflow_lines==0 and block_h<=box_h and max_line_w<=max_w
        if fits_box: break
    bb_ref=(0,top,0,bottom)
    return {
        "tokens": tokens,
        "font": f,
        "font_size": fsize,
        "lines": lines,
        "line_h": line_h,
        "bb_top": bb_ref[1],
        "gap_y": gap_y,
        "block_h": block_h,
        "box_h": box_h,
        "max_line_w": max_line_w,
        "overflow_lines": overflow_lines,
        "fits_box": fits_box,
    }


@lru_cache(maxsize=512)
def _token_sprite(token,font,color):
    # Render once, including the true bbox bearing and outline. Paste at the original origin.
    b=font.getbbox(token,stroke_width=STROKE_W)
    if b[2]<=b[0] or b[3]<=b[1]: return None,b
    im=Image.new('RGBA',(b[2]-b[0],b[3]-b[1]),(0,0,0,0))
    ImageDraw.Draw(im).text((-b[0],-b[1]),token,font=font,fill=color,stroke_width=STROKE_W,stroke_fill=OUTLINE)
    return im,b

def draw_karaoke_subtitle(draw, W, caption, cue_prog, get_font, kw_amber=None, kw_cyan=None,
                          visible=True, y_box1=884, y_box2=1024, frame=None):
    """Draw safe-zone karaoke subtitle; when visible=False (SRT gap), draw empty resting bar."""
    draw.rounded_rectangle((84, y_box1, 1836, y_box2), radius=24, fill=(9, 15, 26), outline=CYAN, width=4)
    if not visible or not caption.strip():
        return

    lay = layout_karaoke_subtitle(draw, caption, get_font, kw_amber=kw_amber, kw_cyan=kw_cyan,
                                  y_box1=y_box1, y_box2=y_box2)
    if not lay["fits_box"]: raise ValueError("Subtitle exceeds safe area; split cue")
    lines = lay["lines"]
    f = lay["font"]
    line_h = lay["line_h"]
    gap_y = lay["gap_y"]
    block_h = lay["block_h"]

    total_chars_w = sum(lw for _, lw in lines)
    p_clamped = max(0.0, min(1.0, cue_prog))
    spoken_budget = total_chars_w * p_clamped

    y_top = y_box1 + 6 + (lay["box_h"] - block_h)/2 - lay["bb_top"]

    acc_w = 0.0
    for li, (line_tks, lw) in enumerate(lines):
        x = W / 2 - lw / 2
        y = y_top + li * (line_h + gap_y)
        for tk, base_col, is_kw, tw in line_tks:
            spoken = (acc_w + tw * 0.30) <= spoken_budget
            if spoken:
                col = base_col if is_kw else WHITE
            else:
                col = base_col if is_kw else DIM_WHITE
            if frame is None:
                draw.text((x, y), tk, font=f, fill=col, stroke_width=STROKE_W, stroke_fill=OUTLINE)
            else:
                glyph,b=_token_sprite(tk,f,col)
                if glyph is not None: frame.paste(glyph,(int(x)+b[0],int(y)+b[1]),glyph)
            x += tw
            acc_w += tw

    bar_w = max(lw for _, lw in lines)
    bx0 = W / 2 - bar_w / 2
    draw.line((bx0, y_box2 - 11, bx0 + bar_w, y_box2 - 11), fill=(26, 44, 68), width=4)
    if p_clamped > 0.02:
        draw.line((bx0, y_box2 - 11, bx0 + bar_w * p_clamped, y_box2 - 11), fill=AMBER, width=4)
