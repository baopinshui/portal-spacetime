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

def math_layer(img,k):
    fade=1-ease(k,425,463)
    show=ease(k,52,88)*fade
    # TeX advance positions from the two reference boxes at 1800 dpi.
    # Both boxes are centred. All matched letters and the map arrow move
    # rigidly, with separate masks for the superscripts and spatial terms.
    sc=72/249.065
    u=ease(k,209,285)
    def pos(x,y):
        return 960+sc*((x-817)*(1-u)+(y-1471)*u)
    y=round(155+136*ease(k,87,144))
    a=pos(0,86)
    b=pos(1334,1920)
    m=pos(473,963)
    h=pos(1011,1597)
    hl=ease(k,313,351)
    color=mix(white,yellow,hl)
    def glyph(name,x,alpha=1.,ink=white):
        paint(img,name,x,y,72,alpha*show,ink)
    # Open the map and its operands, then keep their centres as the scale law appears.
    intro=1-ease(k,52,91)
    for x,drift in [(a,1),(b,-1)]:
        vx=x+drift*intro*37
        glyph('V',vx,1.,color)
        glyph('mu',vx+196*sc,1-ease(k,213,233))
        glyph('time',vx+194*sc,ease(k,233,250),color)
    glyph('sign',m,ease(k,57,84))
    glyph('factor',h-intro*37,1.,color)
    v=ease(k,119,158)
    if v>0:
        w=width('integral',66)
        paint(img,'integral',960-w/2,127,66,v*fade)
    # Reveal each additional term only after the moving letters have made room.
    more=ease(k,248,277)
    glyph('open',a-86*sc,more)
    glyph('open',h-85*sc,more)
    glyph('comma',a+296*sc,more)
    glyph('comma',b+297*sc,more)
    glyph('vec',a+440*sc,more)
    glyph('close',a+642*sc,more)
    glyph('factor',b+440*sc,more)
    glyph('vec',b+763*sc,more)
    glyph('close',b+964*sc,more)
    run=ease(k,321,356)
    for x,r in [(a,a+253*sc),(h,b+253*sc)]:
        underline(img,x,r,y+35,run,hl*fade)

@lru_cache(None)
def focus_mask():
    # Feather out past the type, above the clocks. Keep the surface colour.
    y,x=np.mgrid[278:542,0:364].astype('f')
    def smooth(q):
        t=np.clip(q,0,1)
        return t*t*(3-2*t)
    return (smooth((y-278)/77)*smooth((532-y)/64)*smooth((345-x)/132))[:,:,None]

def behind_readouts(img,k):
    if k<12 or k>=831:return
    amt=ease(k,12,57)*(1-ease(k,781,831))
    roi=img[278:542,:364]
    small=cv.resize(roi,(91,66),interpolation=cv.INTER_AREA)
    # Only the bright markings pull focus as they pass behind the last rows.
    # The wall seams, hands and furniture stay on the original focal plane.
    light=np.clip((np.min(small,axis=2).astype('f')-146.)/53,0.,1.)
    if not light.any():return
    key=cv.GaussianBlur(cv.dilate(light,cv.getStructuringElement(cv.MORPH_ELLIPSE,(15,15))),(19,19),3.6)
    key=np.minimum(1.,key*1.24)
    key=cv.resize(key,(364,264),interpolation=cv.INTER_LINEAR)[:,:,None]
    weight=focus_mask()*key*amt
    soft=cv.resize(cv.GaussianBlur(small,(23,23),4.6),(364,264),interpolation=cv.INTER_CUBIC)
    roi[:]=(roi*(1-weight)+soft*(.91*weight)+.5).astype('uint8')

def compose(img,k):
    behind_readouts(img,k)
    if k<=34 or k>=480:return img
    lift=ease(k,34,69)*(1-ease(k,442,480))
    view=img[:480]
    shrunk=cv.resize(view,(480,120),interpolation=cv.INTER_AREA)
    blurred=cv.resize(cv.GaussianBlur(shrunk,(23,23),3.8),(1920,480),interpolation=cv.INTER_CUBIC)
    # The focus falloff follows the move from one line to two. No opaque panel.
    limit=298+158*ease(k,80,145)
    f=np.clip((np.arange(480,dtype=np.float32)-limit+126)/126,0.,1.)
    weight=(1-f*f*(3-2*f))*lift
    for j,z in enumerate(weight):
        if z==0:break
        cv.addWeighted(view[j],1.-z,blurred[j],.53*z,0.,dst=view[j])
    if 52<k<463:math_layer(img,k)
    return img

def frame(k):
    im=cv.imread(str(here/'full'/f'{k:03d}.png'))
    assert im is not None, k
    return compose(im,k)

if __name__=='__main__':
    d=here/'proof'
    d.mkdir(exist_ok=True)
    files=[]
    for k in [65,80,101,126,154,185,210,230,240,255,265,278,295,320,347,373,402,425,445,463]:
        img=frame(k)
        f=d/f'{k:03d}.png'
        cv.imwrite(str(f),img)
        files.append(img[:356,470:1450])
    sheet=np.vstack([np.hstack(row) for row in np.array_split(files,10)])
    cv.imwrite(str(here/'math.jpg'),cv.resize(sheet,(1470,2670),interpolation=cv.INTER_AREA),[cv.IMWRITE_JPEG_QUALITY,95])
