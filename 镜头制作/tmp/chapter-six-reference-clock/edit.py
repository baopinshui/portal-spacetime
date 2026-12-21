from importlib.util import module_from_spec, spec_from_file_location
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
from PIL import Image

w=Path(__file__).resolve().parent
root=w.parents[1]
old=w.parent/'chapter-six-axis-limit'
previous=w.parent/'chapter-six-flip-clocks'
spec=spec_from_file_location('axis_edit',old/'edit.py')
axis=module_from_spec(spec)
spec.loader.exec_module(axis)
start=89647
cuts=[(89647,89872,'第六节_俯视环绕三钟门.mp4'),
      (89872,90098,'第六节_依次高亮三只圆盘钟.mp4'),
      (90098,90311,'第六节_保留几何中心参考钟.mp4')]
checks=[-1,0,65,224,225,261,337,410,450,451,548,578,605,663]
states=json.loads((w/'states.json').read_text('utf8'))
prior=previous/'dial-delivery/f1333.jpg'
delivery=w/'delivery'
program=w/'program'

def compose(k,folder):
    state=states[k]
    im=axis.media.image(folder/f'f{min(611,k):04d}.jpg')
    if 0<state['remove']<1:
        center=axis.media.image(folder/f'center{k:04d}.jpg')
        im=Image.blend(im,center,state['remove'])
    if state['labelAlpha']>0:
        spacing=abs(state['clocks'][1][0]-state['clocks'][0][0])
        for (x,y),seconds in zip(state['clocks'],state['times']):
            label,base=axis.math_sprite(f'{seconds:.1f}'+r'\,\mathrm{s}',31)
            axis.alpha_paste(im,label,x-label.width/2,y+.40*spacing+54-base,state['labelAlpha'])
    return im

def prepare():
    delivery.mkdir(exist_ok=True)
    src=w/'frames'
    for a,b,name in cuts:
        for k in range(a-start,b-start):
            out=delivery/f'f{k:04d}.jpg'
            if out.exists():continue
            if k==0:
                shutil.copyfile(prior,out)
                continue
            if k>611:
                os.link(delivery/'f0611.jpg',out)
                continue
            plate=src/out.name
            removal=states[k]['remove']
            blending=0<removal<1
            until=time.monotonic()+120
            while not plate.exists() or (blending and not (src/f'center{k:04d}.jpg').exists()):
                if time.monotonic()>until:raise TimeoutError(k)
                time.sleep(.3)
            if states[k]['labelAlpha']>0 or blending:compose(k,src).save(out,quality=98,subsampling=0)
            else:os.link(plate,out)
        dest=root/'剪辑/视频'/name
        if not dest.exists():
            tmp=w/name
            axis.media.ff('-framerate',60,'-start_number',a-start,'-i',delivery/'f%04d.jpg','-frames:v',b-a,'-an',
                          '-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1',
                          '-c:v','libx264','-threads',8,'-preset','fast','-crf',16,'-pix_fmt','yuv420p',
                          '-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
                          '-g',120,'-movflags','+faststart',tmp)
            cap=cv2.VideoCapture(str(tmp))
            assert [cap.get(i) for i in (7,3,4,5)]==[b-a,1920,1080,60],name
            cap.release()
            tmp.replace(dest)
        print('Ready',a,b,flush=True)

def scripts():
    s=(old/'install.jsx').read_text('utf-8-sig').replace(old.name,w.name)
    s=s.replace('第六节_引用时的虚化桌面.mp4','第六节_翻转后圆盘钟读数.mp4')
    s=s.replace('a===87094&&b===87584','a===89434&&b===89647').replace('a<88444&&b>87584','a<90311&&b>89647')
    s=re.sub(r'var edits=\[.*?\];','var edits='+json.dumps(cuts,ensure_ascii=False)+';',s)
    (w/'install.jsx').write_text(s,'utf-8-sig')
    program.mkdir(exist_ok=True)
    s=(old/'proof.jsx').read_text('utf-8-sig').replace(old.name,w.name)
    s=re.sub(r'var frames=\[.*?\]','var frames='+str([start+k for k in checks]),s)
    (w/'proof.jsx').write_text(s,'utf-8-sig')

def verify():
    ns=dict(E=ET,gzip=gzip,Image=Image,np=np)
    src=(w.parent/'chapter-six-intuition/verify.py').read_text('utf8')
    exec(src[src.index('def track_rows'):src.index('before=w/')],ns)
    before=w/'before.prproj'
    project=root/'剪辑/传送门.prproj'
    rows=ns['track_rows'](project)
    for a,b,_ in cuts:rows.remove(('传送门','VideoClipTrack','0','ClipItems',a*4233600000,b*4233600000))
    assert rows==ns['track_rows'](before)
    sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
    from captions import captions
    cap=captions(project)
    assert cap==captions(before)
    assert [(a,b) for a,b,_ in cap if start<=a<90311]==[(a,b) for a,b,_ in cuts]
    errs=[]
    for k in checks:
        im=program/f'pr-{start+k}.png'
        ref=prior if k<0 else delivery/f'f{k:04d}.jpg'
        err=np.abs(ns['rgb'](im)-ns['rgb'](ref)).mean()
        assert err<5,(k,err)
        errs.append(err)
    # Sample the physical clock faces in Premiere itself.
    for selected,k in enumerate([261,337,410,663]):
        im=np.asarray(Image.open(program/f'pr-{start+k}.png').convert('RGB'),dtype=float)
        luma=[]
        for x,y in states[k]['clocks']:
            x,y=round(x),round(y)
            patch=im[y-29:y+29,x-29:x+29]
            luma.append(float(np.median(patch.mean(axis=2))))
        if selected<3:assert luma[selected]>max(v for i,v in enumerate(luma) if i!=selected)+15,(k,luma)
        else:assert luma[0]>185 and max(luma[1:])<180,(k,luma)
    sheet=Image.new('RGB',(1280,720))
    for i,k in enumerate([261,337,410,663]):
        im=axis.media.image(program/f'pr-{start+k}.png')
        sheet.paste(im.resize((640,360),Image.Resampling.LANCZOS),((i%2)*640,(i//2)*360))
    sheet.save(w/'参考钟实帧.jpg',quality=95)
    print('3 aligned clips, captions preserved, 3 light peaks and isolated central clock verified on',len(errs),'Premiere frames; max RGB error',round(max(errs),2))

if __name__=='__main__':globals()[sys.argv[1]]()
