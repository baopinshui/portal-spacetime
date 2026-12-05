from pathlib import Path
import io, math, subprocess, sys
import cv2, numpy as np
from PIL import Image,ImageDraw
from matplotlib import rc_context
from matplotlib.font_manager import FontProperties
from matplotlib.mathtext import math_to_image
import imageio_ffmpeg
r=Path('tmp/chapter-float')
source=Path('tmp/title-cards/cards.py').read_text(encoding='utf-8-sig')
card={};exec(source[:source.index('for name,length,fun in')],card)
ease=card['ease']
# Positions below use a 960 by 540 design frame. All paths are antialiased at full resolution.
S=2
def stroke(layer,points,level,width=3):
    pts=np.int32(np.rint(np.asarray(points)*S*16)).reshape(-1,1,2)
    cv2.polylines(layer,[pts],False,int(level),width,cv2.LINE_AA,4)
def move(pts,offset,angle=0):
    a=math.radians(angle);rot=np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]])
    return np.array(pts)@rot.T+np.array(offset)
# Occlusion contours and the sheet/collar junction of the production cutSheet
# and upperRim/lowerRim meshes, rendered with the desk shot's fold transform.
fold=np.asarray(Image.open(r/'contour3.png').convert('L'))
def rotate_y(a):
    return np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]])
def rotate_x(a):
    return np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]])
with rc_context({'mathtext.fontset':'stix'}):
    data=io.BytesIO()
    math_to_image(r'$R^{\mu\nu}-\frac{1}{2}R\,g^{\mu\nu}=\frac{8\pi G}{c^4}\,T^{\mu\nu}$', data, prop=FontProperties(size=39),dpi=160,format='png')
    gray=255-np.asarray(Image.open(data).convert('L'))
fh,fw=gray.shape
def decorate(i):
    base=card['green'](i)
    alpha=ease((i-21)/43)*(1-ease((i-184)/36))
    if alpha==0:return base
    t=i/60
    ink=np.zeros((1080,1920),np.uint8)
    # Exact inner torus from the film, in units of a. Theta and beta are
    # principal coordinates and both line families lie on this same 3-D surface.
    rot=rotate_x(-.19+.02*np.sin(t*.53))@rotate_y(.16+.025*np.sin(t*.55))
    def net(beta,theta):
        rho=1.-.41*np.cos(theta)
        xyz=np.column_stack((rho*np.sin(beta),.41*np.sin(theta),rho*np.cos(beta)-.55))@rot.T
        xy=xyz[:,:2]*np.array([1.,-1.])*194/(1-xyz[:,2:3]/4.2)
        return move(xy,(211+5*np.sin(.55*t),114+4*np.cos(.57*t)),-13)
    beta=np.linspace(-1.02,1.02,101);theta=np.linspace(-.90,.90,101)
    for j,v in enumerate(np.linspace(beta[0],beta[-1],7)):
        stroke(ink,net(np.full_like(theta,v),theta),85 if j in (0,6) else 58,3 if j in (0,6) else 2)
    for j,v in enumerate(np.linspace(theta[0],theta[-1],5)):
        stroke(ink,net(beta,np.full_like(beta,v)),85 if j in (0,4) else 61,3 if j in (0,4) else 2)
    # One diagonal line of mathematics is occluded by the chapter's portal.
    angle=30+1.15*math.sin(.48*t)
    mh,mw=gray.shape
    mat=cv2.getRotationMatrix2D((mw/2,mh/2),angle,891/mw)
    mat[:,2]+=np.array([520+10*math.sin(.56*t),664+11*math.cos(.66*t)])-[mw/2,mh/2]
    formula=cv2.warpAffine(gray,mat,(1920,1080),flags=cv2.INTER_LINEAR)
    ink=np.maximum(ink,np.uint8(formula.astype(np.float32)*.275))
    fh,fw=fold.shape
    M=cv2.getRotationMatrix2D((fw/2,fh/2),7+1.15*math.sin(.54*t),490/fw)
    M[:,2]+=np.array([1422+12*math.sin(.56*t+1.1),846+9*math.cos(.60*t+.6)])-[fw/2,fh/2]
    outline=cv2.warpAffine(fold,M,(1920,1080),flags=cv2.INTER_LINEAR)
    ink=np.maximum(ink,np.uint8(outline.astype(np.float32)*.40))
    # Open-face pocket watch suspended from its bow, with the crown at twelve.
    center=(850+4*math.sin(.61*t+1.7),87+4*math.cos(.61*t+1.2))
    tilt=18+1.4*math.sin(.59*t)
    def watch(path,shade,width=2):
        stroke(ink,move(path,center,tilt),shade,width)
    arc=np.linspace(0,2*np.pi,121)
    def oval(x,y,rx,ry):
        return np.column_stack((x+rx*np.cos(arc), y+ry*np.sin(arc)))
    for x,y,rx,ry,angle in [(5,-48,5,2.6,-37),(12,-52,4.3,2.2,-19),(19,-53,4.6,2.4,10)]:
        watch(move(oval(0,0,rx,ry),(x,y),angle),70,2)
    watch(oval(0,-39,8,8.5),94,3)
    watch([(-2,-27.5),(-2,-31),(2,-31),(2,-27.5)],85)
    watch([(-3.7,-31),(-4.8,-32.5),(-4,-35.5),(4,-35.5),(4.8,-32.5),(3.7,-31),(-3.7,-31)],98)
    watch(oval(0,0,27.5,27.5),99,3)
    watch(oval(0,0,24,24),71,2)
    for n in range(12):
        angle=n*math.pi/6
        d=np.array([math.sin(angle),-math.cos(angle)])
        watch([d*(18 if n%3==0 else 20), d*22],92 if n%3==0 else 72,2)
    for hour,length,width in [(10+10/60,12,3),(2,17,2)]:
        angle=hour*math.pi/6
        d=np.array([math.sin(angle),-math.cos(angle)])
        watch([-2*d,length*d],108,width)
    watch(oval(0,0,1.4,1.4),110,2)
    # Keep the ring's interior and foreground lettering visually clear.
    u=ease((i-24)/48)
    rim=(1-u)*card['project'](439+min(i,22))+u*card['circle']
    cv2.fillPoly(ink,[np.rint(rim).astype(np.int32)],0,lineType=cv2.LINE_AA)
    cv2.polylines(ink,[np.rint(rim).astype(np.int32)],True,0,7,cv2.LINE_AA)
    arr=np.array(base)
    arr[:,:,:3]=np.maximum(arr[:,:,:3],np.uint8(ink*alpha)[:,:,None])
    return Image.fromarray(arr)
if __name__=='__main__':
    if '--preview' in sys.argv:
        decorate(159).convert('RGB').resize((960,540),Image.Resampling.LANCZOS).save(r/'preview.jpg',quality=95)
    else:
        dest=r/'第一节_惯性传送门与嵌入构造_怀表.mov'
        args=[imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba','-s','1920x1080','-r','60','-i','pipe:0','-c:v','prores_ks','-profile:v','4','-pix_fmt','yuva444p10le','-threads','4',str(dest)]
        with subprocess.Popen(args,stdin=subprocess.PIPE) as enc:
            for i in range(221):enc.stdin.write(decorate(i).tobytes())
            enc.stdin.close()
            if enc.wait():raise RuntimeError('ProRes encode')


