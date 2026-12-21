from pathlib import Path
from importlib.util import module_from_spec, spec_from_file_location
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
spec=spec_from_file_location('axis_edit',old/'edit.py')
axis=module_from_spec(spec)
spec.loader.exec_module(axis)
media=axis.media
prior=old/'delivery/f0859.jpg'
start=88313
cuts=[(88313,88444,'第六节_平动门开始吞入方块.mp4'),
      (88444,88813,'第六节_方块过门与单扇大门出现.mp4'),
      (88813,89195,'第六节_门面三只圆盘钟翻转一周.mp4'),
      (89195,89434,'第六节_三只指针钟的走时差.mp4'),
      (89434,89647,'第六节_翻转后圆盘钟读数.mp4')]
checks=[0,76,130,131,195,253,316,384,499,500,547,614,710,789,875,882,1020,1121,1293,1333]
states=json.loads((w/'states.json').read_text('utf8'))
plates=json.loads((w/'plates.json').read_text('utf8'))

def compose(k,folder):
    state=states[k]
    im=media.image(folder/f'f{plates[k]:04d}.jpg')
    a=state['axisAlpha']
    if a>0:
        x,y=state['gateTop']
        common,cbase=axis.math_sprite(r'\omega=',32)
        tail,tbase=axis.math_sprite(r'0=\frac{v}{\infty}',32)
        left=max(42,x-48-tail.width-common.width-10)
        axis.alpha_paste(im,common,left,y-9-cbase,a)
        axis.alpha_paste(im,tail,left+common.width+10,y-9-tbase,a)
        x,y=state['blockBase']
        axis.alpha_paste(im,axis.block_label,x+100,y-38,a)
    a=axis.ease(k,922,960)
    if a>0:
        spacing=abs(state['clocks'][1][0]-state['clocks'][0][0])
        for (x,y),seconds in zip(state['clocks'],state['times']):
            label,base=axis.math_sprite(f'{seconds:.1f}'+r'\,\mathrm{s}',31)
            axis.alpha_paste(im,label,x-label.width/2,y+.40*spacing+54-base,a)
    return im

def scout():
    grid=Image.new('RGB',(1440,810))
    for i,k in enumerate([0,156,263,395,548,610,712,875,1049]):
        im=compose(k,w/'dial-scout')
        grid.paste(im.resize((480,270),Image.Resampling.LANCZOS),((i%3)*480,(i//3)*270))
    grid.save(w/'圆盘钟预览.jpg',quality=95)

def prepare():
    delivery=w/'dial-delivery'
    delivery.mkdir(exist_ok=True)
    for a,b,name in cuts:
        for k in range(a-start,b-start):
            dest=delivery/f'f{k:04d}.jpg'
            if dest.exists():continue
            if k<500:
                os.link(w/'delivery'/dest.name,dest)
                continue
            src=w/'dial-frames'/f'f{plates[k]:04d}.jpg'
            deadline=time.monotonic()+120
            while True:
                if src.exists() and src.stat().st_size>2:
                    with src.open('rb') as f:
                        f.seek(-2,2)
                        if f.read()==b'\xff\xd9':break
                if time.monotonic()>deadline:raise TimeoutError(src)
                time.sleep(.3)
            if k==0:shutil.copyfile(prior,dest)
            elif k>1049:os.link(delivery/'f1049.jpg',dest)
            elif states[k]['axisAlpha']==0 and k<922:
                os.link(src,dest)
            else:compose(k,w/'dial-frames').save(dest,quality=98,subsampling=0)
        out=root/'剪辑/视频'/name
        if out.exists():
            cap=cv2.VideoCapture(str(out))
            assert [cap.get(i) for i in (7,3,4,5)]==[b-a,1920,1080,60],out
            cap.release()
            continue
        stage=w/name
        media.ff('-framerate',60,'-start_number',a-start,'-i',delivery/'f%04d.jpg',
                 '-frames:v',b-a,'-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1',
                 '-c:v','libx264','-threads',8,'-preset','fast','-crf',16,'-pix_fmt','yuv420p',
                 '-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
                 '-g',120,'-movflags','+faststart',stage)
        cap=cv2.VideoCapture(str(stage))
        assert [cap.get(i) for i in (7,3,4,5)]==[b-a,1920,1080,60]
        cap.release()
        stage.replace(out)
        print('Ready',a,b,flush=True)

def scripts():
    (w/'program').mkdir(exist_ok=True)
    s=(old/'install.jsx').read_text('utf-8-sig').replace(old.name,w.name)
    s=re.sub(r'var edits=\[.*?\];','var edits='+json.dumps(cuts,ensure_ascii=False)+';',s)
    s=s.replace('第六节_引用时的虚化桌面.mp4','第六节_方块相对转轴静止.mp4')
    s=s.replace('if(a===87094&&b===87584&&c.projectItem.getMediaPath()===previous.fsName)joined=true;',
                'if(a===88075&&b===88444&&c.projectItem.getMediaPath()===previous.fsName&&Number(c.inPoint.ticks)===0){joined=c;continue;}')
    s=s.replace('a<88444&&b>87584','a<89647&&b>88313')
    s=s.replace('    try{\n        for(var j=0;j<edits.length;j++){','''    var oldEnd=joined.end,oldOut=joined.outPoint,trim=new Time(),out=new Time();
    trim.ticks=String(88313*T);out.ticks=String((88313-88075)*T);
    try{
        joined.outPoint=out;joined.end=trim;
        if(joined.end.ticks/T!==88313||joined.outPoint.ticks/T!==88313-88075)throw Error('原片尾未裁至入点');
        for(var j=0;j<edits.length;j++){''')
    s=s.replace('s.setPlayerPosition(pos);save();throw err;', 'joined.outPoint=oldOut;joined.end=oldEnd;s.setPlayerPosition(pos);save();throw err;')
    if (w/'before.prproj').exists():
        s=s.replace('/before.prproj','/before-retry.prproj')
    assert 'joined.end=trim;' in s and 'joined.end=oldEnd' in s
    (w/'install.jsx').write_text(s,'utf-8-sig')
    s=(old/'proof.jsx').read_text('utf-8-sig').replace(old.name,w.name)
    s=re.sub(r'var frames=\[.*?\]','var frames='+str([start-1]+[start+k for k in checks]),s)
    (w/'proof.jsx').write_text(s,'utf-8-sig')

def verify():
    ns=dict(E=ET,gzip=gzip,Image=Image,np=np)
    src=(w.parent/'chapter-six-intuition/verify.py').read_text('utf8')
    exec(src[src.index('def track_rows'):src.index('before=w/')],ns)
    before=w/'before.prproj'
    project=root/'剪辑/传送门.prproj'
    rows=ns['track_rows'](project)
    def item(a,b):return ('传送门','VideoClipTrack','0','ClipItems',a*4233600000,b*4233600000)
    for a,b,_ in cuts:rows.remove(item(a,b))
    rows.remove(item(88075,start));rows.append(item(88075,88444))
    assert sorted(rows)==ns['track_rows'](before)
    sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
    from captions import captions
    cap=captions(project)
    assert cap==captions(before) and [(a,b) for a,b,_ in cap if 88444<=a<89647]==[(a,b) for a,b,_ in cuts[1:]]
    t=np.array([r['time'] for r in states]);read=np.array([r['times'] for r in states])
    assert np.all(np.diff(t)>=0) and np.allclose(read,t[:,None]*np.sqrt(1-np.array([0,.4,.8])**2))
    assert np.allclose(read[875],[16,16*np.sqrt(.84),9.6]) and abs(states[875]['angle']-2*np.pi)<1e-12
    errors=[]
    for k in [-1]+checks:
        ref=prior if k<0 else w/'dial-delivery'/f'f{k:04d}.jpg'
        error=np.abs(ns['rgb'](w/'program'/f'pr-{start+k}.png')-ns['rgb'](ref)).mean()
        assert error<5,(k,error)
        errors.append(error)
    # Measure the three long hands on Premiere's final image after projecting
    # the front surfaces, so parallax from the dial thickness is included.
    state=states[-1]
    eye=np.array(state['eye'])
    forward=np.array([.69,.32,2.02])-eye
    forward/=np.linalg.norm(forward)
    right=np.cross(forward,[0,0,1])
    right/=np.linalg.norm(right)
    up=np.cross(right,forward)
    def screen(p):
        ray=p-eye
        scale=540/np.tan(np.deg2rad(27.2/2))/np.dot(forward,ray)
        return np.array([960+scale*np.dot(right,ray),540-scale*np.dot(up,ray)])
    im=np.asarray(Image.open(w/'program'/f'pr-{cuts[-1][1]-1}.png').convert('RGB'),dtype=float)
    red,green,blue=np.moveaxis(im,2,0)
    long_hand=(red>85)&(red<185)&(red>2*green)&(green>blue)
    yy,xx=np.ogrid[:1080,:1920]
    for frac,tau in zip([0,.5,1],state['times']):
        center=np.array([frac*state['radius'],.32-.133*state['clockHalf'],state['radius']+.105])
        x,y=screen(center)
        dist2=(xx-x)**2+(yy-y)**2
        hit_y,hit_x=np.where(long_hand&(dist2<63**2)&(dist2>22**2))
        assert len(hit_x)>40
        measured=np.arctan2(hit_x.mean()-x,y-hit_y.mean())
        theta=tau*np.pi/30
        tip=screen(center+.65*.887*state['clockHalf']*np.array([np.sin(theta),0,np.cos(theta)]))
        expected=np.arctan2(tip[0]-x,y-tip[1])
        assert abs(np.degrees(measured-expected))<3,(tau,measured,expected)
    print('Checked all captions and edits, clock rates, one revolution and',len(errors),'Premiere images, max mean RGB error',round(max(errors),3))

if __name__=='__main__':globals()[sys.argv[1]]()
