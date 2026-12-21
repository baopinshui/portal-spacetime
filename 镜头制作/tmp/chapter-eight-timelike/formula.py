"""Use the typography and focus pull from the free vortex in this chapter."""
import sys, json
from pathlib import Path
from functools import lru_cache
import cv2 as cv
import numpy as np
from scene import here, ease
sys.path.insert(0,str(here.parent/'chapter-eight-vortex'))
import film as style
from film import paint, width, white, mix
yellow=(255,230,35)
from montage import montage
style.root=here/'type'
style.layout=json.loads((style.root/'layout.json').read_text('utf8'))
style.glyph.cache_clear()

def underline(img,a,b,y,growth,opacity):
    if growth<=0 or opacity<=0:return
    x=round((a+b-(b-a)*growth)/2)
    x1=round((a+b+(b-a)*growth)/2)
    roi=img[y-7:y+8,x-5:x1+6]
    tmp=roi.copy()
    cv.line(tmp,(5,7),(x1-x+5,7),(34,20,15),6,cv.LINE_AA)
    cv.line(tmp,(5,7),(x1-x+5,7),yellow[::-1],3,cv.LINE_AA)
    cv.addWeighted(tmp,opacity,roi,1-opacity,0.,dst=roi)

def depth(k):
    return (220+142*ease(k,366,407)+148*ease(k,446,488))
def visibility(k):
    return ease(k,313,352)*(1-ease(k,633,672))
def panel_y(k):
    return round(165+(depth(k)-165)*visibility(k))
def math_layer(img,k):
    fade=1-ease(k,637,667)
    hl=ease(k,431,463)
    color=mix(white,yellow,hl)
    n=55
    style.group(img,['def','metric','field','rest'],[50,50,50],n,102,ease(k,330,361)*fade)
    def arrange(keys,gaps,y,inks,opacity,sz):
        span=sum(width(key,sz) for key in keys)+sum(gaps)
        x=960-.5*span
        boxes=[]
        for key,ink,alpha,gap in zip(keys,inks,opacity,gaps+[0]):
            paint(img,key,x,y,sz,alpha*fade,ink)
            boxes.append((x,x+width(key,sz)))
            x=boxes[-1][-1]+gap
        return boxes
    show=ease(k,369,405)
    row=arrange(['acc','c2','v2','speed'],[3,11,80],246,
          [white,color,white,white],[show]*3+[ease(k,400,434)],n)
    underline(img,*row[1],262,ease(k,443,467),hl*fade)
    u=ease(k,456,492)
    v=ease(k,490,523)
    box=arrange(['a0','light','approx','value','unit'],[10,18,18,13],397,
        [white,yellow,white,yellow,white],[u,u,v,v,v],n)
    underline(img,*box[1],422,ease(k,472,505),u*fade)

@lru_cache(None)
def focus_mask():
    y,x=np.mgrid[390:598,:302].astype('f')
    def fall(q):
        t=np.clip(q,0,1)
        return t*t*(3-2*t)
    return (fall((y-390)/57)*fall((585-y)/54)*fall((295-x)/94))[:,:,None]

def compose(img,k):
    # The 225 degree wall clock passes under the speed readout.
    strength=ease(k,268,312)*(1-ease(k,495,544))
    if strength>0:
        roi=img[390:598,:302]
        soft=cv.GaussianBlur(roi,(25,25),5.)
        mix=focus_mask()*strength
        roi[:]=np.rint(roi*(1-mix)+soft*(.72*mix)).astype('uint8')

    lift=visibility(k)
    if lift<=0:return img
    view=img[:520]
    shrunk=cv.resize(view,(480,130),interpolation=cv.INTER_AREA)
    blurred=cv.resize(cv.GaussianBlur(shrunk,(23,23),3.8),(1920,520),interpolation=cv.INTER_CUBIC)
    limit=depth(k)
    f=np.clip((np.arange(520,dtype=np.float32)-limit+81)/81,0.,1.)
    weight=(1-f*f*(3-2*f))*lift
    for j,z in enumerate(weight):
        if z==0:break
        cv.addWeighted(view[j],1.-z,blurred[j],.53*z,0.,dst=view[j])
    math_layer(img,k)
    return img

def frame(k):
    im=cv.imread(str(here/'full'/f'{k:03d}.png'))
    assert im is not None, k
    return compose(im,k)

