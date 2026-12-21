from pathlib import Path
import sys, math
folder=Path(__file__).resolve().parent
prev=folder.parent/'chapter-eight-pinned-event'
sys.path.insert(0,str(prev))
import pinned as last
from drawing import *
from encode import encode,proof
from math import sinh,cosh,tanh,asinh
start,split,stop=129303,129490,129768
n1=split-start
n=stop-start
cuts=[(0,n1,'第八节_匀加速世界线与渐近线.mp4'),(n1,n,'第八节_等距描出第二条世界线.mp4')]
rows=[[start+a,start+b,name,'',0] for a,b,name in cuts]
export=folder/'export'
export.mkdir(exist_ok=True)
# A pair of Rindler orbits in (h, u=ct). Original chart h=0 is the common asymptote's vertex.
R=C**2/9.8
Q=R+spacing
Utop=7.90
maxEta=asinh(Utop/Q)
penstart,penstop=187,307
revert,rest=324,393
width,height=size
penx=last.anchor[0]
full=77.
track=49.5
oyAll,oyPen=790.,518.
lastu,b0,g0,x0,y0,_,_,_=events(832)
priorOrg=last.anchor-D*[x0,y0]
priorT=priorOrg[1]-603-.86*(priorOrg[1]-O[1])
priorLines=[]
for p in paths(832):
    p=np.vstack((p,p[-1]+np.array([0,.45*(lastu-u0)])))
    priorLines.append(priorOrg+p*D)

def stage(f):
    # Boost only during the pen stroke. No viewport motion while the two tips are on screen.
    traced=asinh((Utop/Q)*progress(penstart,penstop,f,18))
    reset=blend(revert,rest,f)
    phi=traced*(1-reset)
    close=blend(137,187,f)*(1-reset**2)
    mag=full+(track-full)*close
    x=penx-R*mag
    y=oyAll+(oyPen-oyAll)*close
    intro=blend(0,50,f)
    org=priorOrg*(1-intro)+np.array([x,y])*intro
    unit=np.array([mag,-mag*intro+D[1]*(1-intro)])
    return org,unit,traced,phi

def grid_underlay(org,unit,phi):
    beta=tanh(phi);gamma=cosh(phi)
    rect=(np.array([[0,0],[0,height],[width,0],[width,height]])+P-org)/unit
    mask=np.zeros((height*scale,width*scale),np.uint8)
    # Level sets of the two original coordinates after the inverse boost.
    for a,c,interval in [(1.,beta,1.),(beta,1.,C*.2)]:
        k=gamma*(rect[:,0]*a+rect[:,1]*c)/interval
        normal=np.array([a,c])/unit
        tangent=np.array([-normal[1],normal[0]])*(1800/np.linalg.norm(normal))
        for j in range(math.ceil(min(k)),math.floor(max(k))+1):
            foot=org+normal*(interval*j/gamma)/(normal@normal)
            cv2.line(mask,xy(foot-tangent),xy(foot+tangent),48 if j%5 else 56,3 if j%5 else 4,cv2.LINE_AA)
    im=blank();im[:]=[50,91,105,0]
    # The same set of lines projects to shorter spacings at large boosts.
    im[:,:,3]=cv2.convertScaleAbs(mask,alpha=(1+.65*(gamma-1))**(-.8))
    return im

def axes(im,f,org,unit,phi):
    beta=tanh(phi)
    ty=priorT+(126-priorT)*blend(0,50,f)
    tdir=np.array([-beta, -1.])
    hdir=np.array([1.,beta])
    tip=org+(org[1]-ty)*tdir
    arrow(im,org-tdir*80*(1-blend(0,45,f)),tip,A,3.65,23,7.4)
    label(im,tip+[-38,7],'t',61,A)
    if org[1]<1010:
        tip=org+unit[0]*9.96*hdir
        arrow(im,org,tip,A,3.65,23,7.4)
        if tip[1]<975:label(im,tip+[36,0],'h',55,A,1-blend(940,975,tip[1]))
    ray=blend(21,67,f)
    if ray>0:
        limit=unit[0]*(Utop+.24)*ray*math.sqrt(2)
        direction=np.array([1.,-1.])/math.sqrt(2)
        for d in np.arange(12.,limit,35.):
            stroke(im,[org+d*direction,org+min(d+16,limit)*direction],(72,88,91,255),3.2)

def old_marks(im,f):
    # Wipe the previous strokes along their own paths, leaving the sheet and grid in place.
    for j,(pts,col) in enumerate(zip(priorLines,[gold,blue])):
        z=blend(0,29-4*j,f)
        if z>=1:continue
        cap=pts[-1,1]+z*(1009-pts[-1,1])
        old=pts[pts[:,1]>cap]
        head=np.array([np.interp(cap,pts[::-1,1],pts[::-1,0]),cap])
        stroke(im,np.vstack([old,head]),col,6.4)

def orbit(radius,eta0,eta1,org,unit):
    # A boost subtracts the same rapidity from every recorded point.
    eta=np.linspace(eta0,eta1,max(3,2+int((eta1-eta0)*140)))
    coords=np.column_stack([np.cosh(eta),np.sinh(eta)])*radius
    return org+unit*coords

def geometry(f):
    org,unit,eta,phi=stage(f)
    # Both traces are clipped to the same upper time in the displayed chart.
    u=Utop*progress(32,116,f,17)
    yline=orbit(R,-phi,asinh(u/R),org,unit) if u>0 else None
    bline=orbit(Q,-phi,eta-phi,org,unit) if eta>0 else None
    return org,unit,phi,yline,bline

def nib(im,f,org,unit):
    amt=blend(187,200,f)*(1-blend(penstop,revert,f))
    if amt<=0:return
    L=org+unit*[R,0]
    B=org+unit*[Q,0]
    box=np.s_[xy(L)[1]-72*scale:xy(L)[1]+22*scale,xy(L)[0]-21*scale:xy(B)[0]+21*scale]
    if amt<1:under=im[box].copy()
    a=L+[13,0];z=B-[13,0]
    arrow(im,a,z,cream,7.6,20,11.5,True)
    arrow(im,a,z,cyan,4.0,16,8,True)
    label(im,(L+B)/2+[0,-32],'Δh',41,cyan,1,'meas')
    for loc,col in [(L,(255,190,31,255)),(B,(28,184,239,255))]:
        cv2.circle(im,xy(loc),15*scale,A,-1)
        cv2.circle(im,xy(loc),round(12.2*scale),col,-1)
    if amt<1:
        im[box]=cv2.cvtColor(cv2.addWeighted(premul(im[box]),amt,premul(under),1-amt,0),cv2.COLOR_mRGBA2RGBA)
def frame(f):
    org,unit,phi,yline,bline=geometry(f)
    im=grid_underlay(org,unit,phi)
    axes(im,f,org,unit,phi)
    if f<30:old_marks(im,f)
    for ps,col in [(yline,gold),(bline,blue)]:
        if ps is not None:stroke(im,ps,col,6.4)
    nib(im,f,org,unit)
    im[:,:,3]=cv2.multiply(im[:,:,3],margins(),scale=1/255)
    img=background(222).copy()
    sl=np.s_[72:1008,316:1604]
    fg=cv2.resize(premul(im),size,interpolation=cv2.INTER_AREA)
    img[sl]=compose(img[sl],fg)
    return img
def scout():
    seed=last.pinned(276)
    print('seam errors',np.abs(seed.astype(float)-frame(0)).mean(),np.max(np.abs(seed.astype(float)-frame(0))))
    samples=[0,15,31,51,84,125,152,169,187,213,225,245,269,310,335,365,385,418]
    images=[]
    for f in samples:
        im=Image.fromarray(frame(f))
        d=ImageDraw.Draw(im)
        d.text((960,1013),['因此，如果保留门静止的条件，','重力下静止的两门会具有不同的固有加速度，'][int(f>=n1)],font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',41),fill='white',anchor='mm',stroke_fill='black',stroke_width=3)
        d.text((22,18),str(f),font=font(10),fill='white')
        images.append(np.array(im.resize((512,288),Image.Resampling.LANCZOS)))
    Image.fromarray(np.vstack([np.hstack(images[j:j+3]) for j in range(0,len(images),3)])).save(folder/'scout.jpg',quality=95,subsampling=0)
if __name__=='__main__':scout()
