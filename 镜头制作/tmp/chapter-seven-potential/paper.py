from functools import lru_cache
from io import BytesIO
import json
import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageOps
from matplotlib import mathtext,rc_context
from matplotlib.font_manager import FontProperties
from scipy.interpolate import PchipInterpolator
from run import *
from field import left,right,top,bottom,xl,xr,upper,lower,g,metres

page=np.asarray(Image.open(fall/'paper.png').convert('RGB'))
size=(1920,1080)
ink=(31,44,49)
fontdir=Path('C:/Windows/Fonts')
digits=ImageFont.truetype(str(fontdir/'cambria.ttc'),30)
def ease(a,b,t):
    f=float(np.clip((t-a)/(b-a),0,1))
    return f**3*(10+f*(-15+6*f))


@lru_cache(maxsize=None)
def formula(tex,height):
    out=BytesIO()
    with rc_context({'mathtext.fontset':'stix'}):
        mathtext.math_to_image('$'+tex+'$',out,prop=FontProperties(size=30),dpi=180,format='png',color='black')
    mask=ImageOps.invert(Image.open(out).convert('L'))
    mask=mask.crop(mask.getbbox())
    return mask.resize((round(mask.width*height/mask.height),height),Image.Resampling.LANCZOS)


def write(im,tex,height,x,y,color=ink):
    mask=formula(tex,height)
    im.paste(color,(round(x),round(y),round(x)+mask.width,round(y)+mask.height),mask)
    return mask.width


def bezier(points):
    t=np.linspace(0,1,181)[:,None]
    a,b,c,d=np.array(points,float)
    return (1-t)**3*a+3*(1-t)**2*t*b+3*t*t*(1-t)*c+t**3*d


def path(*curves):
    points=np.vstack([bezier(curves[i])[int(i>0):] for i in range(len(curves))])
    return points,np.r_[0,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]


p0=(1181,155);p=(995,530)
paths=[
    path([p0,(1180,252),(1174,367),(1117,411)],[(1117,411),(1066,451),(1008,453),p],
         [p,(984,594),(993,649),(985,lower)]),
    path([(985,upper),(986,431),(1011,472),p],[p,(973,576),(950,654),(943,lower)]),
    path([(943,upper),(941,446),(944,499),p])]
# The paired endpoints agree exactly on the two sides of each mouth.
timing=[(start+16,branches+25),(branches+26,branches+181),(branches+182,branches+286)]
first_progress=PchipInterpolator([start+16,local-54,local+75,branches-50,branches+25],[0,.14,.64,.95,1])


def partial(idx,frac):
    points,length=paths[idx];dist=length[-1]*frac
    tip=np.array([np.interp(dist,length,points[:,i]) for i in (0,1)])
    return np.vstack([points[length<dist],tip]),tip


def stroke(canvas,points,color,width):
    if len(points)>1:
        cv2.polylines(canvas,[np.rint(np.array(points)*16).astype(np.int32)],False,color,width,cv2.LINE_AA,4)


def draw_paths(frame):
    if frame<=timing[0][0]:return Image.fromarray(page)
    out=page.copy()
    for n,(a,b) in enumerate(timing):
        if frame<a:break
        phase=float(first_progress(min(b,frame))) if n==0 else ease(a,b,frame)
        line,tip=partial(n,phase)
        stroke(out,line,ink,4)
        active=n
    x,y=tip
    passed=active>0 or y>=p[1]
    if passed:
        cv2.circle(out,tuple(p),6,ink,2,cv2.LINE_AA)
    cv2.circle(out,(round(x*16),round(y*16)),int(4.5*16),(24,55,65),-1,cv2.LINE_AA,4)
    image=Image.fromarray(out)
    if passed:write(image,'P',21,p[0]+10,p[1]-17)
    # A fixed paper scale and a common zero at the lower page edge define every reading.
    value=g*metres*(bottom-y)-active*g*8
    dx,dy=round(x-233),round(y-65 if min(abs(y-upper),abs(y-lower))<48 else y+10)
    panel=ImageDraw.Draw(image)
    if frame<timing[-1][1]:
        write(image,r'\nabla^2\Phi\simeq 0',28,dx,dy)
    else:
        dx=round(x-300)
        write(image,r'\Phi_{n+1}(P)-\Phi_n(P)=-gH',29,dx,dy)
    shift=write(image,r'\Phi_{\gamma}=',27,dx,dy+36)
    num=f'{value:.1f}'.replace('-','−')
    panel.text((dx+shift+5,dy+32),num,font=digits,fill=ink,anchor='lt')
    pos=dx+shift+13+panel.textlength(num,font=digits)
    write(image,r'\mathrm{J/kg}',23,pos,dy+37)
    if frame<start+32:return Image.blend(Image.fromarray(page),image,ease(start+16,start+32,frame))
    return image


def heat_image():
    data=np.load(w/'potential.npy')
    vmax=g*(bottom-top)*metres
    palette=np.array([[25,36,108],[38,81,161],[30,139,164],[73,174,164],[218,187,80],[221,125,55],[174,52,53]])
    def colors(f):
        return np.stack([np.interp(f,np.linspace(0,1,len(palette)),palette[:,j]) for j in range(3)],axis=-1)
    rgb=colors(data/vmax)
    light=page[top:bottom,left:right].mean(axis=2)/235
    field=np.uint8(np.clip(rgb*(.93+.07*light[:,:,None]),0,255))
    new=page.copy();new[top:bottom,left:right]=field
    lines=json.loads((w/'lines.json').read_text('utf8'))
    base_count=int((w/'outer-count.txt').read_text())
    for i,line in enumerate(lines):
        if i==base_count:outside=new.copy()
        pts=np.array(line);stroke(new,pts,(83,96,105),4);stroke(new,pts,(245,249,246),2)
        arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
        for d in np.arange(min(47,arc[-1]*.55),arc[-1]-4,121):
            i=np.searchsorted(arc,d);vec=pts[i]-pts[max(0,i-2)]
            vec/=np.linalg.norm(vec);ortho=np.array([-vec[1],vec[0]])
            triangle=[pts[i]+vec*5,pts[i]-vec*5+ortho*4,pts[i]-vec*5-ortho*4]
            cv2.fillConvexPoly(new,np.rint(np.array(triangle)*16).astype(np.int32),(249,250,248),cv2.LINE_AA,4)
    # Thinner sampling in the outer field joins the central detail gradually.
    xx,yy=np.meshgrid(np.arange(new.shape[1]),np.arange(new.shape[0]))
    blend=np.clip(np.minimum.reduce([xx-xl+86,xr+86-xx,yy-upper+33,lower+33-yy])/36.,0,1)
    new=np.uint8(outside+(new.astype(float)-outside)*blend[:,:,None])
    for y,col in [(upper,(22,119,157)),(lower,(174,106,11))]:
        # Keep the original short coloured gates legible over the scalar field.
        aa=page[y-6:y+7,xl-2:xr+2].astype(float)
        mask=np.max(np.abs(aa-np.array(col)),axis=2)<65
        new[y-6:y+7,xl-2:xr+2][mask]=aa[mask]
    image=Image.fromarray(new)
    # Put the key in the desk margin so it does not hide a field line.
    kx,ky=left-240,top+27
    write(image,r'\Phi\;(\mathrm{J/kg})',28,kx,ky,(248,249,239))
    bar=np.uint8(colors(np.linspace(0,1,177)[None,:].repeat(12,axis=0)))
    image.paste(Image.fromarray(bar),(kx,ky+40))
    pen=ImageDraw.Draw(image)
    for x,text,align in [(kx,'0','lt'),(kx+176,f'{vmax:.0f}','rt')]:
        pen.text((x,ky+57),text,anchor=align,font=ImageFont.truetype(str(fontdir/'cambria.ttc'),23),fill='white',stroke_width=1,stroke_fill='#28565a')
    return image


def mark(image,t):
    a=np.array(image)
    for p,q,u in [((742,310),(1168,769),ease(0,.55,t)),((1170,309),(744,770),ease(.44,1,t))]:
        if u<=0:continue
        end=np.array(p)+(np.array(q)-p)*u
        for color,width in [((96,38,39),15),((242,75,65),10)]:
            stroke(a,[p,end],color,width)
    return Image.fromarray(a)


class Diagram:
    def __init__(self):
        self.last=draw_paths(negative)
        self.heat=heat_image()
        self.cross=mark(self.heat,1)

    def frame(self,a):
        if a<negative:return draw_paths(a)
        if a<negative+54:return Image.blend(self.last,self.heat,ease(negative,negative+53,a))
        if a<unique+75:return self.heat
        if a<unique+104:return mark(self.heat,(a-unique-75)/28)
        return self.cross


if __name__=='__main__':
    scene=Diagram()
    for a in [local+80,branches+230,negative-1,negative+74,unique+115]:
        scene.frame(a).resize((960,540)).save(w/f'paper-{a}.jpg',quality=95)
