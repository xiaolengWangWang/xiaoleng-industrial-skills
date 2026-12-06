"""Reusable device showcase, serial logical polling, and data-register scenes.
Timing is a pedagogical normalized timeline, not measured wire or speech timing.
"""
import math
import v10_protocol as proto
import v10_shapes as shapes
import v10_layout as layout

MODES=('device_showcase','sequential_polling','register_matrix')

def text(value):
    if not isinstance(value,str) or not value.strip() or '\n' in value or '\r' in value:
        raise ValueError('expected nonempty single-line label')
    return value

def validate_config(mode,cfg):
    text(cfg.get('title'))
    if mode=='device_showcase':
        devices=cfg.get('devices')
        if not isinstance(devices,list) or not 2<=len(devices)<=4: raise ValueError('showcase requires 2–4 devices')
        for d in devices:
            if not isinstance(d,dict): raise ValueError('invalid showcase device')
            shapes.resolve_device_kind(d.get('kind')); text(d.get('label')); text(d.get('role'))
        text(cfg.get('summary'))
    elif mode=='sequential_polling':
        shapes.resolve_device_kind(cfg.get('master_kind')); text(cfg.get('master_label'))
        stations=cfg.get('stations')
        if not isinstance(stations,list) or not 2<=len(stations)<=3: raise ValueError('polling requires 2–3 stations')
        ids=[]
        for s in stations:
            if not isinstance(s,dict): raise ValueError('invalid station')
            sid=s.get('id'); outcome=s.get('outcome')
            if type(sid) is not int or not 1<=sid<=247 or sid in ids: raise ValueError('invalid or duplicate unicast station ID')
            if outcome not in ('response','timeout'): raise ValueError('invalid polling outcome')
            ids.append(sid); shapes.resolve_device_kind(s.get('kind')); text(s.get('label'))
    elif mode=='register_matrix':
        entries=cfg.get('entries')
        if not isinstance(entries,list) or len(entries)!=4 or any(not isinstance(e,dict) for e in entries): raise ValueError('matrix requires four logical data areas')
        if [e.get('area') for e in entries]!=list(proto.DATA_AREAS): raise ValueError('matrix must contain all four logical data areas in order')
        for e in entries:
            for k in ('before','after'): proto.validate_data_operation(e['area'],e.get('operation'),e.get('fc'),e.get(k))
            text(e.get('example'))
    else: raise ValueError('unknown animation mode')

def polling_phase(stations,t,duration):
    if not stations or not math.isfinite(t) or not math.isfinite(duration) or duration<=0: raise ValueError('invalid polling timeline')
    p=max(0.,min(1.-1e-9,t/duration))*len(stations)
    i=int(p); q=p-i
    if q<.36: return i,'request',q/.36
    if q<.55: return i,'wait',(q-.36)/.19
    if stations[i]['outcome']=='timeout': return i,'timeout',(q-.55)/.45
    return i,'response',(q-.55)/.45

def path_point(points,p):
    lengths=[math.dist(a,b) for a,b in zip(points,points[1:])]; distance=max(0,min(1,p))*sum(lengths)
    for a,b,l in zip(points,points[1:],lengths):
        if l and distance<=l: return (a[0]+(b[0]-a[0])*distance/l,a[1]+(b[1]-a[1])*distance/l)
        distance-=l
    return points[-1]

def register(engine):
    v=engine
    def put(draw,rect,txt,col=v.WHITE,size=42,min_size=24):
        layout.centered_text(draw,rect,txt,v.get_font,col,size,min_size)
    def header(frame,draw,cfg,t):
        put(draw,(64,96,1856,172),cfg['title'],v.CYAN,52,32)
        # Dedicated mascot column, bounded independently of the technical region.
        m=v.load_mascot(cfg['mascot'],365)
        if m.width>310: m=v.load_mascot(cfg['mascot'],int(365*310/m.width))
        v.draw_grounded_mascot(frame,cfg['mascot'],m.height,1710-m.width//2,460,t)
    def note(draw,txt,col=v.CYAN):
        draw.rounded_rectangle((64,799,1496,866),radius=16,fill=(13,26,43),outline=col,width=2)
        put(draw,(82,807,1478,858),txt,v.WHITE,34)
    @v.register_scene('device_showcase')
    def showcase(frame,draw,cfg,t,tg,ent,ctx):
        header(frame,draw,cfg,tg)
        ds=cfg['devices']; p=max(0,min(.999999,t/ctx['cue']['dur'])); active=int(p*len(ds))
        cells=layout.cells(64,1496,len(ds),20)
        # Logical rule-sharing illustration, not an electrical or measured topology.
        xs=[(a+b)//2 for a,b in cells]
        put(draw,(64,176,1496,215),'统一通信规则（逻辑示意）',v.CYAN,30)
        draw.line((xs[0],234,xs[-1],234),fill=(77,104,132),width=5)
        for x in xs: draw.line((x,234,x,268),fill=(77,104,132),width=4)
        draw.line((xs[active],234,xs[active],268),fill=v.CYAN,width=6)
        v.draw_glow_orb(draw,xs[active],234+34*(p*len(ds)-active),v.CYAN,r=8)
        for i,(d,(a,b)) in enumerate(zip(ds,cells)):
            x=(a+b)//2; col=v.CYAN if i==active else v.EMERALD
            draw.rounded_rectangle((a,268,b,737),radius=18,fill=(13,28,46),outline=col if i==active else (55,80,100),width=3)
            v.draw_cartoon_device(draw,x,443,b-a-44,300,col,'',kind=d['kind'],state='comm' if i==active else 'idle',t=tg,frame=frame)
            put(draw,(a+12,584,b-12,638),d['label'],v.WHITE,42)
            put(draw,(a+12,646,b-12,698),d['role'],col,32)
        note(draw,cfg['summary'])
    @v.register_scene('sequential_polling')
    def polling(frame,draw,cfg,t,tg,ent,ctx):
        header(frame,draw,cfg,tg); stations=cfg['stations']; i,phase,q=polling_phase(stations,t,ctx['cue']['dur'])
        mx=780; bus_y=454; source=(mx,355)
        v.draw_cartoon_device(draw,mx,267,280,205,v.CYAN,'',kind=cfg['master_kind'],state='comm',t=tg,frame=frame)
        put(draw,(98,208,490,282),cfg['master_label'],v.CYAN,38)
        xs=[(a+b)//2 for a,b in layout.cells(78,1482,len(stations),20)]
        wire=(77,104,132)
        draw.line((mx,355,mx,bus_y),fill=wire,width=6)
        draw.line((xs[0],bus_y,xs[-1],bus_y),fill=wire,width=6)
        put(draw,(80,385,490,430),'共享总线（逻辑示意）',v.WHITE,30)
        for j,(s,x) in enumerate(zip(stations,xs)):
            draw.line((x,bus_y,x,505),fill=wire,width=5)
            col=v.RED if j==i and phase=='timeout' else v.EMERALD if j==i and phase=='response' else v.CYAN
            state='alarm' if j==i and phase=='timeout' else 'comm' if j==i else 'idle'
            v.draw_cartoon_device(draw,x,608,285,220,col,'',kind=s['kind'],state=state,t=tg,frame=frame)
            put(draw,(x-196,708,x+196,758),f"{s['id']:02d} · {s['label']}",v.WHITE,34)
        path=[source,(mx,bus_y),(xs[i],bus_y),(xs[i],505)]
        color=v.EMERALD if phase=='response' else v.RED if phase=='timeout' else v.CYAN
        if phase=='response': path=path[::-1]
        draw.line(path,fill=color,width=7,joint='curve')
        if phase in ('request','response'):
            x,y=path_point(path,q); v.draw_glow_orb(draw,x,y,color,r=13)
            # Direction marker uses a local path tangent; never draw a response arrow in timeout.
            a=path_point(path,max(0,q-.025)); b=path_point(path,min(1,q+.025))
            dx,dy=b[0]-a[0],b[1]-a[1]; norm=math.hypot(dx,dy)
            if norm:
                ux,uy=dx/norm,dy/norm
                tip=(x+18*ux,y+18*uy)
                draw.polygon([tip,(x-8*ux-8*uy,y-8*uy+8*ux),(x-8*ux+8*uy,y-8*uy-8*ux)],fill=color)
        label={'request':'发送请求','wait':'等待目标站应答','response':'响应返回','timeout':'等待超时 · 无响应'}[phase]
        note(draw,f"站号 {stations[i]['id']:02d} · {label} · 事务结束后再轮询下一站",color)
    @v.register_scene('register_matrix')
    def matrix(frame,draw,cfg,t,tg,ent,ctx):
        header(frame,draw,cfg,tg); p=max(0,min(.999999,t/ctx['cue']['dur'])); active=int(p*4); changed=(p*4-active)>.45
        for j,e in enumerate(cfg['entries']):
            a=64+(j%2)*728; y=195+(j//2)*293; b=a+704; col=(v.CYAN,v.EMERALD,v.AMBER,v.PURPLE)[j]
            name,prefix,width,access,reads,writes=proto.DATA_AREAS[e['area']]; value=e['after'] if j<active or (j==active and changed) else e['before']
            draw.rounded_rectangle((a,y,b,y+278),radius=18,fill=(13,28,46),outline=col if j==active else (67,87,112),width=4)
            put(draw,(a+14,y+10,b-14,y+57),f'{prefix} · {name} · {width} bit · {access}',col,36)
            bitstr=format(value,f'0{width}b'); bw=34 if width==16 else 72; gap=5; total=width*bw+(width-1)*gap; start=(a+b-total)//2
            for k,bit in enumerate(bitstr):
                x=start+k*(bw+gap); draw.rounded_rectangle((x,y+75,x+bw,y+131),radius=5,fill=col if bit=='1' else (30,46,66),outline=col,width=2)
                put(draw,(x+1,y+77,x+bw-1,y+129),bit,v.DARK if bit=='1' else v.WHITE,27,20)
            put(draw,(a+12,y+146,b-12,y+192),f"FC{e['fc']:02d} · {'读' if e['operation']=='read' else '写'} · {value}",v.WHITE,37)
            put(draw,(a+12,y+196,b-12,y+227),e['example'],col,27)
            fc_label="常用读 FC"+"/".join(f"{n:02d}" for n in reads)+( " · 写 FC"+"/".join(f"{n:02d}" for n in writes) if writes else " · 禁止写")
            put(draw,(a+12,y+232,b-12,y+265),fc_label,v.WHITE,24)
        note(draw,'逻辑数据区 · 功能码为十进制 · 实际映射以设备点表为准')
    return MODES
