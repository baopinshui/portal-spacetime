from pathlib import Path
import sys, os, json, subprocess as sp
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
import gzip
import xml.etree.ElementTree as ET
from functools import lru_cache

w=Path(__file__).resolve().parent
media=w.parents[1]/'剪辑/视频'
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
rows=json.loads((w/'live.json').read_text('utf-8-sig'))
rates={(r[0],r[1],r[3]):r[7] for r in json.loads((w/'rates.json').read_text('utf-8-sig'))}
start,metric,question,title,speech,end=122743,123086,123403,123641,123971,124029
count=end-start
S=(448,252)
cv2.setNumThreads(2)
layout=[
    14957,68183,9280,111270,46055,
    113630,26340,39540,17460,85175,
    60850,34945,121300,'home',30130,
    98530,'next',109424,7310,51975,
    56151,106100,16835,118670,42845]
slots={(i%5-3,i//5-2):key for i,key in enumerate(layout)}

def decode(path,first,n,size,alpha=False,step=1,extra='',speed=1):
    ww,hh=size;ch=4 if alpha else 3
    filt=('fps=60,' if step==1 else f"fps=60,select='not(mod(n,{step}))',")
    if speed!=1:filt=f'setpts=(PTS-STARTPTS)/{speed:.14g},tpad=stop_mode=clone:stop_duration=0.05,'+filt
    filt+=extra+f'scale={ww}:{hh}:flags=area'+('' if alpha else ':in_color_matrix=bt709:in_range=tv:out_range=pc')
    args=[ff,'-v','error','-threads','2','-ss',str(first*speed/60),'-i',path,'-an','-filter_threads','2',
          '-vf',filt,'-fps_mode','passthrough','-frames:v',str(n),'-threads','1',
          '-pix_fmt','bgra' if alpha else 'bgr24','-f','rawvideo','pipe:1']
    with sp.Popen(args,stdout=sp.PIPE,bufsize=ww*hh*ch*2) as p:
        try:
            for i in range(n):
                buf=p.stdout.read(ww*hh*ch)
                if len(buf)!=ww*hh*ch:raise ValueError((str(path),first,n,i))
                yield np.frombuffer(buf,np.uint8).reshape(hh,ww,ch)
        finally:p.stdout.close()
        if p.wait():raise ValueError(path)

def overlay(bg,layer,linear=False):
    m=layer[:,:,3]
    x,y,ww,hh=cv2.boundingRect(m)
    if ww==0:return
    u=bg[y:y+hh,x:x+ww];v=layer[y:y+hh,x:x+ww]
    if v[:,:,3].min()==255:u[:]=v[:,:,:3]
    else:
        alpha=v[:,:,3:4].astype(np.float32)/255
        if linear:
            mix=linear_lut[u]*(1-alpha)+linear_lut[v[:,:,:3]]*alpha
            u[:]=srgb_lut[np.rint(mix*4095).astype(np.uint16)]
        else:u[:]=np.rint(u+(v[:,:,:3].astype(np.float32)-u)*alpha).astype(np.uint8)

colors=np.arange(256,dtype=np.float32)/255
linear_lut=np.where(colors<=.04045,colors/12.92,((colors+.055)/1.055)**2.4)
colors=np.arange(4096,dtype=np.float32)/4095
srgb_lut=np.rint(255*np.where(colors<=.0031308,12.92*colors,1.055*colors**(1/2.4)-.055)).astype(np.uint8)
@lru_cache(None)
def placements():
    doc=ET.fromstring(gzip.decompress((media.parent/'传送门.prproj').read_bytes()))
    ids={e.get('ObjectID'):e for e in doc if e.get('ObjectID')}
    by_item={}
    for item in doc.findall('VideoClipTrackItem'):
        name=ids[item.find('.//SubClip').get('ObjectRef')].findtext('Name')
        f=int(item.findtext('.//Start') or 0)//4233600000
        ch=ids[item.find('.//Components').get('ObjectRef')]
        for link in ch.findall('.//Components/Component'):
            co=ids[link.get('ObjectRef')]
            if co.findtext('.//DisplayName')!='运动':continue
            params={p.findtext('Name'):p.findtext('StartKeyframe','').split(',')[1] for el in co.findall('.//Params/Param') for p in [ids[el.get('ObjectRef')]] if p.findtext('StartKeyframe')}
            by_item[(name,f)]=(tuple(map(float,params.get('位置','0.5:0.5').split(':'))),float(params.get('缩放','100'))/100,tuple(map(float,params.get('锚点','0.5:0.5').split(':'))))
    return by_item
@lru_cache(None)
def dimensions(path):
    if path.suffix.lower() in ('.png','.jpg','.jpeg'):
        from PIL import Image
        with Image.open(path) as im:return im.size
    line=sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','csv=p=0',path],encoding='utf8')
    return tuple(map(int,line.strip().split(',')[:2]))

def fill_program(arr,first,step,size,tracks=(0,1,2),allow_gaps=False):
    n=len(arr);last=first+(n-1)*step;covered=np.zeros(n,bool)
    for tr,a,b,name,offset,source,disabled in rows:
        if tr not in tracks or disabled or b<=first or a>last:continue
        lo=max(0,(a-first+step-1)//step);hi=min(n,(b-first+step-1)//step)
        if lo>=hi:continue
        if tr==0:covered[lo:hi]=True
        path=Path(source)
        if tr and path.suffix.lower() not in ('.mov','.png'):continue
        at=(0,0); scaled=size
        if tr:
            sw,sh=dimensions(path)
            (px,py),mag,(ax,ay)=placements().get((name,a),((.5,.5),1,(.5,.5)))
            scaled=max(1,round(sw*mag*size[0]/1920)),max(1,round(sh*mag*size[1]/1080))
            at=round(px*size[0]-ax*scaled[0]),round(py*size[1]-ay*scaled[1])
            if scaled[0]>4*size[0] or scaled[1]>4*size[1]:continue
        def paste(dest,fg):
            x,y=at;sx,sy=scaled
            l=max(0,x);t=max(0,y);r=min(size[0],x+sx);b=min(size[1],y+sy)
            if l<r and t<b:overlay(dest[t:b,l:r],fg[t-y:b-y,l-x:r-x],linear=True)
        if path.suffix.lower() in ('.png','.jpg','.jpeg'):
            im=cv2.imdecode(np.fromfile(path,np.uint8),cv2.IMREAD_UNCHANGED)
            small=cv2.resize(im,scaled,interpolation=cv2.INTER_AREA)
            if small.ndim==3 and small.shape[2]==4:
                for frame in arr[lo:hi]:paste(frame,small)
            elif not tr:arr[lo:hi]=small
        elif path.exists():
            f=offset+first+lo*step-a
            for j,im in enumerate(decode(path,f,hi-lo,scaled,tr!=0,step,speed=rates.get((tr,a,name),1)),lo):
                if tr:paste(arr[j],im)
                else:arr[j]=im
        else:raise FileNotFoundError(path)
    if not allow_gaps:assert covered.all(),(first, np.where(~covered)[0][:5])

def make_proxy(job):
    key,first,n,size,step=job
    dest=w/'cache'/(str(key)+'.raw')
    if '--refresh' not in sys.argv and dest.exists() and dest.stat().st_size==n*size[0]*size[1]*3:return
    tmp=dest.with_suffix('.part')
    arr=np.memmap(tmp,'uint8','w+',shape=(n,size[1],size[0],3))
    fill_program(arr,first,step,size)
    arr.flush();del arr
    os.replace(tmp,dest)

def prepare():
    (w/'cache').mkdir(exist_ok=True)
    jobs=[(key,key,(count+1)//2,S,2) for key in layout if isinstance(key,int)]
    # Near the starting camera, the eight neighbouring tiles briefly occupy
    # more pixels than a tile in the wall. Use their higher resolution frames.
    for (x,y),key in slots.items():
        if isinstance(key,int) and abs(x)<=1 and abs(y)<=1:
            jobs.append((str(key)+'-near',key,89,(896,504),2))
    with ThreadPoolExecutor(3) as pool:
        for _ in pool.map(make_proxy,jobs):pass
    print('prepared',len(jobs),'native timeline extracts')

if __name__=='__main__':prepare()
