from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import gzip
import json
import os
import re
import shutil
import sys
import time
import xml.etree.ElementTree as ET

import cv2
import numpy as np
from PIL import Image,ImageDraw

w=Path(__file__).resolve().parent
root=w.parents[1]
old=w.parent/'chapter-six-reference-clock'
base=w.parent/'chapter-six-axis-limit'
spec=spec_from_file_location('center_arrow_math',base/'edit.py')
axis=module_from_spec(spec)
spec.loader.exec_module(axis)
start,join,claim,end=90282,90311,90484,90840
cuts=[(start,join,'第六节_中心钟淡为门心点.mp4'),(join,claim,'第六节_棋盘方块射向翻转门.mp4'),
      (claim,end,'第六节_方块与门心的相对速度.mp4')]
checks=[-1,0,16,28,29,98,146,201,202,258,299,323,400,504,557]
states=json.loads((w/'states.json').read_text('utf8'))
previous=old/'delivery/f0635.jpg'
outgoing=axis.media.image(previous)
delivery=w/'delivery'
program=w/'program'

def annotated(im,state):
    alpha=state['velocityInk']
    if alpha<=0:return im
    u=np.asarray(state['axis']);n=np.array([-u[1],u[0]])
    base=np.asarray(state['arrowBase']);length=state['arrowLength']
    points=np.array([base+u*x+n*y for x,y in [(0,-3),(length-19,-3),(length-19,-9),
                     (length,0),(length-19,9),(length-19,3),(0,3)]])
    lo=np.floor(points.min(0)-4).astype(int);hi=np.ceil(points.max(0)+4).astype(int)
    size=tuple((hi-lo).tolist());ss=3
    glyph=Image.new('RGBA',tuple(ss*(hi-lo)))
    poly=[tuple(p) for p in np.rint((points-lo)*ss).astype(int).tolist()]
    draw=ImageDraw.Draw(glyph)
    draw.polygon(poly,fill='#f9dd9a')
    draw.line(poly+[poly[0]],fill='#24403f',width=3*ss,joint='curve')
    sprite=glyph.resize(size,Image.Resampling.LANCZOS)
    axis.alpha_paste(im,sprite,*lo,alpha)
    label,baseline=axis.math_sprite('v',35)
    p=base+(length+12)*u
    axis.alpha_paste(im,label,p[0],p[1]+10-baseline,alpha)
    return im

def compose(k,folder):
    s=states[k]
    plate=0 if k<=39 else min(k,504)
    im=axis.media.image(folder/f'f{plate:04d}.jpg')
    if s['arrival']<1:im=Image.blend(outgoing,im,s['arrival'])
    return annotated(im,s)

def sheet(name,indices,get):
    im=Image.new('RGB',(1280,720))
    for i,k in enumerate(indices):
        im.paste(get(k).resize((640,360),Image.Resampling.LANCZOS),((i%2)*640,(i//2)*360))
    im.save(w/name,quality=94)

def scout():
    sheet('门心速度预览.jpg',[0,146,323,504],lambda k:compose(k,w/'scout'))

def prepare():
    delivery.mkdir(exist_ok=True)
    for a,b,name in cuts:
        for k in range(a-start,b-start):
            dest=delivery/f'f{k:04d}.jpg'
            if dest.exists():continue
            if k==0:
                shutil.copyfile(previous,dest)
                continue
            if k>504:
                os.link(delivery/'f0504.jpg',dest)
                continue
            plate=w/'frames'/f'f{(0 if k<=39 else k):04d}.jpg'
            deadline=time.monotonic()+120
            while not plate.exists():
                if time.monotonic()>deadline:raise TimeoutError(plate)
                time.sleep(.3)
            if states[k]['arrival']==1 and states[k]['velocityInk']==0:os.link(plate,dest)
            else:compose(k,w/'frames').save(dest,quality=98,subsampling=0)
        asset=root/'剪辑/视频'/name
        if not asset.exists():
            stage=w/name
            axis.media.ff('-framerate',60,'-start_number',a-start,'-i',delivery/'f%04d.jpg','-frames:v',b-a,'-an',
                          '-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1',
                          '-c:v','libx264','-threads',8,'-preset','fast','-crf',16,'-pix_fmt','yuv420p',
                          '-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
                          '-g',120,'-movflags','+faststart',stage)
            reader=cv2.VideoCapture(str(stage))
            assert [reader.get(i) for i in (7,3,4,5)]==[b-a,1920,1080,60]
            reader.release();stage.replace(asset)
        print('Ready',a,b,flush=True)

def scripts():
    s=(old/'install.jsx').read_text('utf-8-sig').replace(old.name,w.name)
    s=s.replace('第六节_翻转后圆盘钟读数.mp4','第六节_保留几何中心参考钟.mp4')
    s=re.sub(r'var edits=\[.*?\];','var edits='+json.dumps(cuts,ensure_ascii=False)+';',s)
    s=s.replace('if(a===89434&&b===89647&&c.projectItem.getMediaPath()===previous.fsName)joined=true;',
                'if(a===90098&&b===90311&&c.projectItem.getMediaPath()===previous.fsName&&Number(c.inPoint.ticks)===0){joined=c;continue;}')
    s=s.replace('a<90311&&b>89647','a<90840&&b>90282')
    s=s.replace('    try{\n        for(var j=0;j<edits.length;j++){','''    var oldEnd=joined.end,oldOut=joined.outPoint,trim=new Time(),out=new Time();
    trim.ticks=String(90282*T);out.ticks=String((90282-90098)*T);
    try{
        joined.outPoint=out;joined.end=trim;
        if(joined.end.ticks/T!==90282||joined.outPoint.ticks/T!==184)throw Error('衔接点不符');
        for(var j=0;j<edits.length;j++){''')
    s=s.replace('s.setPlayerPosition(pos);save();throw err;', 'joined.outPoint=oldOut;joined.end=oldEnd;s.setPlayerPosition(pos);save();throw err;')
    assert 'joined.outPoint=out;' in s and 'joined=c;continue;' in s
    (w/'install.jsx').write_text(s,'utf-8-sig')
    program.mkdir(exist_ok=True)
    s=(old/'proof.jsx').read_text('utf-8-sig').replace(old.name,w.name)
    s=re.sub(r'var frames=\[.*?\]','var frames='+str([start+k for k in checks]),s)
    (w/'proof.jsx').write_text(s,'utf-8-sig')

def verify():
    ns=dict(E=ET,gzip=gzip,Image=Image,np=np)
    src=(w.parent/'chapter-six-intuition/verify.py').read_text('utf8')
    exec(src[src.index('def track_rows'):src.index('before=w/')],ns)
    before=w/'before.prproj';project=root/'剪辑/传送门.prproj'
    rows=ns['track_rows'](project)
    def interval(a,b):return ('传送门','VideoClipTrack','0','ClipItems',a*4233600000,b*4233600000)
    for a,b,_ in cuts:rows.remove(interval(a,b))
    rows.remove(interval(90098,start));rows.append(interval(90098,join))
    assert sorted(rows)==ns['track_rows'](before)
    sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
    from captions import captions
    cap=captions(project)
    assert cap==captions(before) and [(a,b) for a,b,_ in cap if join<=a<end]==[(join,claim),(claim,end)]
    errs=[]
    for k in checks:
        actual=program/f'pr-{start+k}.png'
        ref=previous if k<0 else delivery/f'f{k:04d}.jpg'
        err=np.abs(ns['rgb'](actual)-ns['rgb'](ref)).mean()
        assert err<5,(k,err)
        errs.append(err)
    # Confirm the annotation direction from observed displacement, independent
    # of its constructed arrow, and first contact with the swept plane.
    for k in range(306,500):
        step=np.subtract(states[k+1]['center'],states[k]['center'])
        assert np.dot(step/np.linalg.norm(step),states[k]['axis'])>.99999
    assert min(s['clearance'] for s in states)>-1e-10 and abs(states[504]['clearance'])<1e-10
    sheet('门心速度实帧.jpg',[0,146,323,557],lambda k:axis.media.image(program/f'pr-{start+k}.png'))
    print('Verified join, captions, contact, direction and',len(errs),'Premiere frames. Max RGB error',round(max(errs),2))

if __name__=='__main__':globals()[sys.argv[1]]()
