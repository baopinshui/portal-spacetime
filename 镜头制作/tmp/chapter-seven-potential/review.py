from collections import Counter
from pathlib import Path
import os
import json
import sys
import subprocess as sp
import numpy as np
from PIL import Image

from film import w,root,media,start,end,clear,replay,win_end,style,rows,names
sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
from captions import captions
sys.path.insert(0,str(w.parent/'chapter-seven-gravity-orbit'))
from verify import contents,video_row,reduced


def stamp(k):
    t=round(100*k/60)
    return f'0:{t//6000:02}:{(t//100)%60:02}.{t%100:02}'


def source_project():
    # Shot frame numbers below refer to the cut before the manuscript reorder.
    saved=w.parent/'line-sync-1209-reorder/before-传送门.prproj'
    return saved if saved.exists() else root/'剪辑/传送门.prproj'


def build():
    shots=w/'encoded-frequency'
    lines=captions(source_project())
    ass=['[Script Info]','ScriptType: v4.00+','PlayResX: 1920','PlayResY: 1080','ScaledBorderAndShadow: yes',
         '[V4+ Styles]','Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
         'Style: Film,Microsoft YaHei,41,&H00FFFFFF,&H000000FF,&H001B1713,&H60000000,-1,0,0,0,100,100,0,0,1,3,1,2,35,35,32,1',
         '[Events]','Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
    for a,b,t in lines:
        if a<end and b>start:
            ass.append(f'Dialogue: 0,{stamp(max(a,start)-start)},{stamp(min(b,end)-start)},Film,,0,0,0,,{t}')
    (w/'dialogue.ass').write_text('\n'.join(ass),'utf-8-sig')
    # Explicit durations avoid the concat demuxer's millisecond MP4 rounding.
    manifest=[]
    for a,b,name,_,_ in rows[:4]:
        manifest += [f"file 'encoded-frequency/{name}'",f'duration {(b-a)/60:.9f}']
    (w/'v1.txt').write_text('\n'.join(manifest)+'\n','utf8')
    filt=(f'[0:v]settb=1/60,setpts=N[base];[1:v]settb=1/60,setpts=N+{replay-start}[win];'
          f'[2:v]settb=1/60,setpts=N+{clear-start}[hud];'
          f'[base][hud]overlay=eof_action=pass:enable=gte(n\\,{clear-start})[under];'
          f'[under][win]overlay=eof_action=pass:enable=between(n\\,{replay-start}\\,{win_end-start-1}),ass=dialogue.ass[v]')
    sp.run([style.ff,'-y','-loglevel','error','-f','concat','-safe','0','-i','v1.txt',
            '-i',shots/names[4],'-i',shots/names[5],'-filter_complex_threads','3','-filter_complex',filt,
            '-map','[v]','-an','-frames:v',str(end-start),'-r','60','-c:v','libx264','-threads','5','-crf','15',
            '-preset','fast','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709',
            '-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',w/'review.mp4'],check=True,cwd=w)
    style.probe(w/'review.mp4',end-start)


def validate():
    current=source_project();before=w/'编辑前.prproj'
    initial=contents(before);final=contents(current)
    assert not initial-final and final-initial==Counter(video_row(v,a,b,name) for a,b,name,_,v in rows)
    assert captions(before)==captions(current)
    proof=json.loads((w/'travel.json').read_text())
    assert proof['frequency'] and proof['maxTransitions']>500 and proof['interiorFrames']>0
    assert abs(proof['exit']['speed']-(end-1-124472-191)*.008*9.8)<1.e-8
    errors=[]
    for a in [125133,125780,126363,127280]:
        q=Image.open(w/f'pr-{a}.png')
        v=style.read_one(w/'review.mp4',a-start)
        err=np.abs(reduced(q)-reduced(v)).mean()
        assert err<5.5,(a,err)
        errors.append(round(err,2))
    output=root/'视频输出/纸面引力势与双门连续下坠.mp4'
    if not output.exists():os.link(w/'review.mp4',output)
    assert os.path.samefile(output,w/'review.mp4')
    print('saved project tracks, captions, 2348 preview frames, Premiere sampled errors',errors)


if __name__=='__main__':
    for op in sys.argv[1:]:
        {'build':build,'validate':validate}[op]()
