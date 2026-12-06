"""Video release review: automated evidence + independent manual evaluation."""
import argparse, hashlib, json, math, re
from pathlib import Path
RUBRIC={'technical_accuracy':25,'cover_brand':10,'body_visual':20,'animation':15,'subtitle':10,'video_encoding':10,'audio':10}

def stage_samples(scene,duration):
    if not math.isfinite(duration) or duration<=0: raise ValueError('invalid scene duration')
    mode=scene['mode']; cfg=scene.get('cfg',{}); f={0.,.1,.5,.9,.999}
    if mode=='sequential_polling':
        n=len(cfg['stations']); f.update((i+q)/n for i in range(n) for q in (.01,.18,.37,.45,.56,.78,.99))
    elif mode in ('device_showcase','register_matrix','packet_blocks','three_cards'):
        n={'device_showcase':len(cfg.get('devices',[])),'register_matrix':4,'packet_blocks':4,'three_cards':3}[mode]
        if n: f.update((i+q)/n for i in range(n) for q in (.02,.3,.48,.75,.98))
    elif mode=='polling_bus':
        n=len(cfg['slaves']); f.update(t/duration for i in range(n) for q in (.1,.5,.8) if (t:=(i+q)*1.8)<duration)
    return sorted({round(x*duration,6) for x in f})

def _ms(s):
    h,m,sec,ms=map(int,re.split('[:,]',s))
    if m>59 or sec>59: raise ValueError('invalid SRT clock field')
    return ((h*60+m)*60+sec)*1000+ms

def read_srt(path):
    text=Path(path).read_text(encoding='utf-8-sig').strip(); rows=[]
    for i,block in enumerate(re.split(r'\r?\n\s*\r?\n',text),1):
        lines=block.splitlines()
        if len(lines)<3 or lines[0]!=str(i): raise ValueError('invalid SRT cue index/content')
        m=re.fullmatch(r'(\d{2}:\d{2}:\d{2},\d{3}) --> (\d{2}:\d{2}:\d{2},\d{3})',lines[1])
        if not m: raise ValueError('invalid SRT timing')
        a,b=map(_ms,m.groups()); caption='\n'.join(lines[2:])
        if a<0 or b<=a or (rows and a<rows[-1][1]) or not caption.strip(): raise ValueError('overlap/empty SRT cue')
        rows.append((a,b,caption))
    return rows

def verify_srt(path,cues,duration):
    rows=read_srt(path)
    if len(rows)!=len(cues): raise ValueError('SRT cue count differs from timeline')
    for (a,b,text),cue in zip(rows,cues):
        if (a,b,text)!=(round(cue['start']*1000),round(cue['end']*1000),cue['caption']): raise ValueError('SRT content or timing differs from timeline')
    if rows[-1][1]>round(duration*1000): raise ValueError('SRT exceeds video duration')
    return True

def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''): h.update(b)
    return h.hexdigest()

def grade(checks,hashes,review=None):
    review=review or {}; ratings={}; missing=[]
    if review and any(review.get(k)!=x for k,x in hashes.items()): raise ValueError('review hashes do not match actual artifacts')
    for name in RUBRIC:
        item=review.get('criteria',{}).get(name,{})
        value=item.get('score'); evidence=item.get('evidence')
        if type(value) not in (int,float) or not math.isfinite(value) or not 0<=value<=100 or not isinstance(evidence,str) or not evidence.strip(): missing.append(name); continue
        ratings[name]=value
    signoff=all(isinstance(review.get(k),str) and review[k].strip() for k in ('reviewer','review_date','technical_sources','speech_alignment_evidence'))
    score=round(sum(RUBRIC[k]*ratings[k]/100 for k in RUBRIC),2) if not missing else None
    required={'encoding_decode_black','srt_timeline','voice_audio_signal','publication_loudness'}
    gates=review.get('gates',{})
    gate_ids={f'G{i:02d}' for i in range(1,12)}
    gate_reviewed=isinstance(gates,dict) and set(gates)==gate_ids and all(isinstance(x,dict) and x.get('status')=='PASS' and isinstance(x.get('evidence'),str) and x['evidence'].strip() for x in gates.values())
    # Native canvas, full-frame collision, and actual word alignment are not available
    # in this engine release: do not accept an unverified manual assertion of them.
    eligible=required.issubset(checks) and all(x=='passed' for x in checks.values()) and not missing and signoff and gate_reviewed and checks.get('native_render_proven')=='passed' and checks.get('all_frames_layout_proven')=='passed' and checks.get('word_alignment_proven')=='passed' 
    return {**hashes,'automatic_checks':checks,'manual_scores':ratings,'unreviewed':missing,'manual_score':score,'release_eligible':eligible,'full_marks':eligible and all(ratings[k]==100 for k in RUBRIC),'status':'accepted' if eligible else 'pending_or_failed','gate_reviewed':gate_reviewed}

def evaluate(video,srt,review=None):
    import v10_quality as quality
    import v10_audio as audio
    info=quality.media_info(video); streams=info['streams']; main=[v for v in streams if v['codec_type']=='video' and not v.get('disposition',{}).get('attached_pic')]
    if len(main)!=1: raise ValueError('one primary video required')
    v=main[0]; aud=[a for a in streams if a['codec_type']=='audio']; a,b=map(int,v['avg_frame_rate'].split('/')); fps=a/b; dur=float(v.get('duration',info['format']['duration']))
    checks={}; issues=[]
    def check(name,fn):
        try: checks[name]='passed' if fn() else 'failed'
        except Exception as exc: checks[name]='failed'; issues.append(f'{name}: {exc}')
    check('encoding_decode_black',lambda: (v['width'],v['height']) in ((2560,1440),(3840,2160)) and fps==30 and bool(quality.verify_video(video,v['width'],v['height'],fps,dur,bool(aud))))
    check('srt_timeline',lambda: bool((rows:=read_srt(srt))) and rows[0][0]>=900 and rows[-1][1]<=round(dur*1000)+1)
    check('voice_audio_signal',lambda: bool(aud) and audio.inspect_audio_quality(Path(video),expected_dur=dur,max_dur_diff=.06)['ok'])
    check('publication_loudness',lambda: bool(aud) and bool(audio.verify_loudness(video)))
    for key in ('native_render_proven','all_frames_layout_proven','word_alignment_proven'):
        checks[key]='not_run'
    result=grade(checks,{'video_sha256':digest(video),'srt_sha256':digest(srt)},review); result['issues']=issues; return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('video');p.add_argument('srt');p.add_argument('--review');p.add_argument('--out',required=True);a=p.parse_args()
    r=evaluate(a.video,a.srt,json.loads(Path(a.review).read_text(encoding='utf-8')) if a.review else None)
    Path(a.out).write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8');print(r['status']);raise SystemExit(0 if r['release_eligible'] else 2)
