from pathlib import Path
import cv2 as cv, numpy as np, math,subprocess,sys
from cams import motion,centers,angles,d
cv.setNumThreads(2)
W,H=1920,1080
def read(name): return cv.imdecode(np.fromfile(str(d/(name+'.png')),np.uint8),cv.IMREAD_COLOR)
title=read('title');title[:, :960]=0
def frame_image(key,n):
    import time
    p=d/(key+str(n)+'.jpg')
    for _ in range(300):
        if p.exists() and (d/('desk'+str(min(n+1,715))+'.jpg')).exists():
            img=cv.imdecode(np.fromfile(str(p),np.uint8),cv.IMREAD_COLOR)
            if img is not None:return img
        time.sleep(.2)
    raise RuntimeError(p)
focal=540/np.tan(np.deg2rad(18.5));vertical=np.array([0,0,1.])
def project(p):
    v=p-eye;z=v@forward
    return np.stack([960+focal*(v@right)/z,540-focal*(v@up)/z],axis=-1)
def fixed(x):return np.int32(np.rint(x*16))
def ease(x):
    x=np.clip(x,0,1);return x*x*(3-2*x)
tangents=[np.array([np.cos(a),np.sin(a),0]) for a in angles]
depth_axes=[np.cross(vertical,h) for h in tangents]
# Both halves initially meet on the same ripple. Each weave contracts onto its own rim.
def surface(side,u,v,t,m):
    x=(u-1+side)*4.35-.38;y=.8+2.33*v
    z=1.96+.47*np.sin(1.08*x-.61*t+.51*v)+.33*np.cos(1.85*v+.48*x+.5*t)
    p=np.stack(np.broadcast_arrays(x,y,z),axis=-1)
    phase=np.pi*v+.30*(u-.5)*(1-m)
    rim=centers[side]+1.27*(np.cos(phase)[...,None]*tangents[side]+np.sin(phase)[...,None]*vertical)
    return p*(1-m)+rim*m
def meshpaths(t,m):
    a=np.linspace(0,1,61);b=np.linspace(-1,1,89);paths=[]
    for side in (0,1):
        for u in np.linspace(0,1,13):paths.append(surface(side,u+0*b,b,t,m))
        for v in np.linspace(-1,1,15):paths.append(surface(side,a,v+0*a,t,m))
    return paths
def composite(frame,mask,bgr):
    x,y,w,h=cv.boundingRect(mask)
    if not w:return
    region=frame[y:y+h,x:x+w];a=mask[y:y+h,x:x+w,None].astype(np.float32)/255
    region[:]=region*(1-a)+np.asarray(bgr)*a
def lines(paths,brightness=255):
    mask=np.zeros((H,W),np.uint8)
    cv.polylines(mask,[fixed(project(p)) for p in paths],False,int(brightness),1,cv.LINE_AA,4)
    return mask
def lattices():
    back=[];front=[]
    vals=np.linspace(-1.55,1.55,5)
    for c,h,j in zip(centers,tangents,depth_axes):
        def point(x,y,z):return c+h*x+j*y+vertical*z
        for a in vals:
            for b in vals:
                for ax in range(3):
                    if ax==0:ends=[point(x,a,b) for x in vals]
                    elif ax==1:ends=[point(a,y,b) for y in vals]
                    else:ends=[point(a,b,z) for z in vals]
                    for p,q in zip(ends,ends[1:]):
                        lst=front if np.dot((p+q)/2-c,j)*np.dot(eye-c,j)>0 else back
                        lst.append(np.array([p,q]))
    return lines(back,103),lines(front,133)

def scaled(mask,u):return cv.convertScaleAbs(mask,alpha=float(u))
phase=np.linspace(0,2*np.pi,241)
def apertures():
    rings=[fixed(project(c+1.27*(np.cos(phase)[:,None]*h+np.sin(phase)[:,None]*vertical))) for c,h in zip(centers,tangents)]
    disk_masks=[];outlines=[]
    for ring in rings:
        mask=np.zeros((H,W),np.uint8);cv.fillPoly(mask,[ring],255,cv.LINE_AA,4);disk_masks.append(mask)
        mask=np.zeros((H,W),np.uint8);cv.polylines(mask,[ring],True,255,2,cv.LINE_AA,4);outlines.append(mask)
    return disk_masks,outlines
def through(frame,i,amt):
    x,y,w,h=cv.boundingRect(disk_masks[i]);area=frame[y:y+h,x:x+w];v=views[i][y:y+h,x:x+w]
    a=disk_masks[i][y:y+h,x:x+w,None].astype(np.float32)*(amt/255);area[:]=area*(1-a)+v*a
def shot(n):
    global eye,forward,right,up,views,disk_masks,outlines
    eye,target=motion(n)
    forward=(target-eye)/np.linalg.norm(target-eye)
    right=np.cross(forward,[0,0,1]);right/=np.linalg.norm(right)
    up=np.cross(right,forward)
    frame=frame_image('desk',n)
    if n<82:
        mask=np.zeros((H,W),np.uint8);r=182+1250*ease((n-6)/74)
        cv.circle(mask,(640,540),round(r),round(255*ease(n/25)),-1,cv.LINE_AA)
        frame=cv.merge([cv.multiply(ch,mask,scale=1/255) for ch in cv.split(frame)])
        cv.circle(frame,(640,540),round(r),tuple(round(c*(1-ease((n-4)/53))) for c in (229,232,225)),2,cv.LINE_AA) if n<58 else None
        frame=cv.addWeighted(frame,1,title,1-ease(n/30),0)
        return frame
    visibility=ease((n-177)/56);m=ease((n-438)/108);grid=ease((n-510)/81)
    if visibility and m<1:
        paths=meshpaths((n-177)/60,m)
        shadow=[p*np.array([1,1,0])+np.array([.1,.2,.01]) for p in paths]
        mask=cv.GaussianBlur(lines(shadow,80),(0,0),4.5)
        composite(frame,scaled(mask,visibility*(1-m)),(16,19,23))
        composite(frame,scaled(lines(paths),visibility*(1-.25*m)),(224,237,242))
    if n>=212 and n<470:
        mask=np.zeros((H,W),np.uint8)
        cv.putText(mask,'?',tuple(np.rint(project(np.array([4.7,1.2,2.65]))+[0,7*(1-ease((n-212)/35))]).astype(int)),cv.FONT_HERSHEY_DUPLEX,2.45,255,3,cv.LINE_AA)
        composite(frame,scaled(mask,ease((n-212)/38)*(1-ease((n-428)/40))),(214,236,250))
    if m:
        back,front=lattices()
        disk_masks,outlines=apertures()
        face=ease((m-.52)/.48)
        composite(frame,scaled(back,grid),(250,251,254))
        if face:
            views=[frame_image("through"+str(k),n) for k in (0,1)]
            for i in (1,0):
                through(frame,i,face);composite(frame,scaled(outlines[i],face),(228,242,252))
        composite(frame,scaled(front,grid),(248,250,252))
    return frame
def save(n,im):cv.imencode('.jpg',cv.resize(im,(768,432)))[1].tofile(str(d/(str(n)+'.jpg')))
if '--sample' in sys.argv:
    for n in [0,34,130,305,480,590]:save(n,shot(n))
else:
    dst=Path('剪辑/视频/第一节_桌面俯视下降至近景.mp4')
    enc=subprocess.Popen([sys.argv[1],'-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-r','60','-i','pipe:0','-c:v','libx264','-threads','6','-preset','veryfast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(dst)],stdin=subprocess.PIPE)
    for n in range(716):
        buf=shot(n).tobytes()
        enc.stdin.write(buf)
    enc.stdin.close();sys.exit(enc.wait())


