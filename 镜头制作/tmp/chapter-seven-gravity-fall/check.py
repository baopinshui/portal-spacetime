from collections import Counter
from io import BytesIO
import os
from pathlib import Path
import subprocess as sp
import sys
import numpy as np
from PIL import Image

from compose_fall import (w,prev,start,playhead,count,edits,media,video,push,labels,inset,old)
sys.path.insert(0,str(prev))
from verify import contents,video_row,reduced
sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
from captions import captions


def timestamp(frame):
    t=round(frame*1000/60)
    return f'00:00:{t//1000:02},{t%1000:03}'


def review():
    before=w/'编辑前.prproj'
    project=media.parent/'传送门.prproj'
    changes=contents(project)
    initial=contents(before)
    assert not initial-changes and changes-initial==Counter(video_row(v,a,b,n) for a,b,n,_,v in edits)
    script=captions(project)
    assert script==captions(before)
    active=[(max(a,start)-start,min(b,playhead+1)-start,t) for a,b,t in script if start<b and a<=playhead]
    subs=w/'片段.srt'
    subs.write_text('\n\n'.join(f'{i}\n{timestamp(a)} --> {timestamp(b)}\n{t}' for i,(a,b,t) in enumerate(active,1)),'utf8')
    result=w/'preview.mp4'
    filt='[0:v][1:v]concat=n=2:v=1:a=0[scene];[scene][2:v]overlay=eof_action=pass[h];[h][3:v]overlay=eof_action=pass[film]'
    sp.run([old.ff,'-v','error','-y','-i',media/video,'-i',media/push,'-i',media/labels,'-i',media/inset,'-i',subs,
            '-filter_complex_threads','3','-filter_complex',filt,'-map','[film]','-map','4:s:0',
            '-c:s','mov_text','-metadata:s:s:0','language=zho','-disposition:s:0','0',
            '-c:v','libx264','-crf','15','-preset','fast','-threads','4','-pix_fmt','yuv420p',
            '-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
            '-movflags','+faststart',result],check=True)
    old.probe(result,count)
    for color in ([22,119,157],[174,106,11]):
        bbox=[]
        for filename in ('paper-before.png','paper.png'):
            rgb=np.asarray(Image.open(w/filename).convert('RGB'))
            yy,xx=np.where(np.all(rgb==color,axis=2))
            bbox.append((xx.min(),xx.max(),yy.min(),yy.max()))
        a,b=bbox
        assert (b[1]-b[0]+1)*2==a[1]-a[0]+1 and a[2:]==b[2:] and sum(a[:2])==sum(b[:2]),bbox
        print('paper line bounds',bbox)
    for k in [0,83,278,430,460]:
        rendered=Image.open(w/f'pr-{start+k}.png')
        preview=old.read_one(result,k)
        err=np.abs(reduced(rendered)-reduced(preview)).mean()
        print('Premiere frame',k,round(err,2))
        assert err<6,(k,err)
    final=media.parents[1]/'视频输出/低速双门自由落体与纸面.mp4'
    if not final.exists():os.link(result,final)
    assert os.path.samefile(result,final)


if __name__=='__main__':
    review()
