from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import gzip,xml.etree.ElementTree as E,sys,os,json
import numpy as np,cv2
from encode import w,prev,dest,prep,flight

lo,cut,end=109404,110695,111438
samples=[lo+620,lo+900,cut-1,cut,cut+90,cut+188,cut+270,cut+480,cut+660,end-1]
def prepare():
    text=(prev/'proof.jsx').read_text('utf8').replace('chapter-seven-dust-speed','chapter-seven-dust-sweep')
    i=text.index('var frames=');j=text.index(';for(var i=',i)
    (w/'proof.jsx').write_text(text[:i]+'var frames='+json.dumps(samples)+text[j:],'utf8')
def plot():
    root=w.parents[1]
    sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
    from captions import captions
    src=(w.parent/'chapter-six-intuition/verify.py').read_text('utf8')
    defs={'gzip':gzip,'E':E};exec(src[src.index('def track_rows'):src.index('def rgb(')],defs)
    tracks=defs['track_rows'];after=root/'剪辑/传送门.prproj';before=w/'before.prproj'
    rows=tracks(after);T=4233600000;rows.remove(('传送门','VideoClipTrack','0','ClipItems',cut*T,end*T))
    assert rows==tracks(before) and captions(before)==captions(after)
    wl=json.loads((w/'flight/scene.json').read_text())['worldline']
    assert wl[0]['state']['q'][1]==1.77 and any(s['state']['chart']!=0 for s in wl)
    b=wl[-1];v=np.array(b['U'][1:])/b['U'][0]
    assert b['state']['q'][0]<-9 and np.linalg.norm(v-[0,0,.4])<1e-7
    errors=[]
    for f in samples:
        source=Image.open(w/('native' if f<cut else 'flight')/f'f{f-lo:04d}.png').convert('RGBA')
        if f>=111251+12:source.alpha_composite(Image.open(w/'legend.png'),(42,32))
        pr=np.asarray(Image.open(w/f'PR-{f}.png').convert('RGB'));a=np.asarray(source.convert('RGB'))
        def reduced(im):return cv2.resize(im[284:906],(480,155),interpolation=cv2.INTER_AREA).astype(float)
        err=np.abs(reduced(pr)-reduced(a)).mean();errors.append(round(err,3))
        assert err<2,(f,err)
        if f>=111251+12:
            assert np.abs(pr[32:145,42:390].astype(float)-a[32:145,42:390]).mean()<5
    picked=[samples[i] for i in (0,1,2,5,6,9)];out=Image.new('RGB',(1320,2*274),'#17191b')
    d=ImageDraw.Draw(out);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)
    for j,f in enumerate(picked):
        x=j%3*440;y=j//3*274;out.paste(Image.open(w/f'PR-{f}.png').convert('RGB').resize((440,248),Image.Resampling.LANCZOS),(x,y))
        d.text((x+7,y+251),f'{f//3600:02}:{f//60%60:02}:{f%60:02}',fill='white',font=font)
    out.save(w/'尘埃扫过与共速出射_PR实帧.jpg',quality=94)
    print('PR frame errors',errors,'outgoing camera velocity',v)
if __name__=='__main__':prepare() if 'prepare' in sys.argv else plot()
