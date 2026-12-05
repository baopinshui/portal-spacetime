"""Independent double-precision reference: a mouth is a disk thickened by a ball.
Inside the slab, squared distance to the disk is convex on a straight ray.
Bracket the minimum by its monotone derivative. This is only a diagnostic reference.
"""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

w=Path(__file__).resolve().parent
def load(name):return np.asarray(Image.open(w/name).convert('RGB'))
for tag in ('fourth','fifth'):
    conf=json.loads((w/f'baseline-{tag}.json').read_text())
    h,ww=conf['height'],conf['width']
    camera=conf['camera'];cam=np.array(camera['state']['q']);basis=np.array(camera['E'])[:,1:]
    raw=load(f'baseline-{tag}-hit.png')[:,:,0]>127
    cy,cx=np.where(raw); left,right=cx.min()-8,cx.max()+9;top,bottom=cy.min()-8,cy.max()+9
    region=np.s_[top:bottom,left:right]
    j,i=np.mgrid[top:bottom,left:right]
    px=(2*(i+.5)-ww)/ww;py=(h-2*(j+.5))/ww
    tan=np.tan(np.deg2rad(conf['settings']['fov']/2))
    directions=basis[2]+px[:,:,None]*tan*basis[0]+py[:,:,None]*tan*basis[1]
    directions/=np.linalg.norm(directions,axis=-1)[:,:,None]
    expected=np.zeros(i.shape,bool);faces=np.zeros_like(expected)
    for m in conf['mouths']:
        v=np.array(m['velocity']);gamma=(1-v@v)**-.5
        # Inverse Lorentz boost of (T, camera-centre) and of the incident ray.
        delta=cam-np.array(m['center']);g=gamma**2/(gamma+1)
        p=(delta+(g*(delta@v)-gamma*camera['coordinateTime'])*v)@np.array(m['basis']).T
        kt=conf['settings']['rayMix']-1
        d=(directions+(g*(directions@v)-gamma*kt)[:,:,None]*v)@np.array(m['basis']).T
        tz1=(-.3-p[2])/d[:,:,2];tz2=(.3-p[2])/d[:,:,2]
        lo=np.maximum(np.minimum(tz1,tz2),0);hi=np.maximum(tz1,tz2)
        entrance=p+lo[:,:,None]*d
        faces|=(hi>=lo)&(np.hypot(entrance[:,:,0],entrance[:,:,1])<=2)
        valid=hi>=lo
        for _ in range(44):
            mid=(lo+hi)/2;q=p+mid[:,:,None]*d;r=np.hypot(q[:,:,0],q[:,:,1])
            grad=np.maximum(r-2,0)/np.maximum(r,1.e-100)*(q[:,:,0]*d[:,:,0]+q[:,:,1]*d[:,:,1])+q[:,:,2]*d[:,:,2]
            lo,hi=np.where(grad<0,mid,lo),np.where(grad<0,hi,mid)
        q=p+((lo+hi)/2)[:,:,None]*d
        expected|=valid&(np.square(np.maximum(np.hypot(q[:,:,0],q[:,:,1])-2,0))+q[:,:,2]**2<=.3**2+1.e-13)
    print(tag,'total hits',expected.sum(),'curved rim first hits',(expected&~faces).sum())
    for mode in ('baseline','local'):
        det=load(f'{mode}-{tag}-hit.png')[:,:,0]>127
        fp=(det[region]&~expected).sum()+det.sum()-det[region].sum()
        fn=expected&~det[region]
        print(mode,'missed',fn.sum(),'false positives',fp,'missed planar faces',(fn&faces).sum())
        assert (fn&faces).sum()<10
    np.save(w/f'truth-{tag}.npy',expected)
    im=Image.new('RGB',(ww,h));im.paste(Image.fromarray(expected.astype('uint8')*255),(left,top));im.save(w/f'truth-{tag}.png')
