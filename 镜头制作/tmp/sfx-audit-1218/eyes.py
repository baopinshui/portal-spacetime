from scan import *
import cv2 as cv,numpy as np
cv.setNumThreads(1)
def grab(i,off,size):
 v,a,b,o,h,p,_,name=rows[i]
 if Path(p).suffix.lower() in ('.png','.jpg'):
    im=cv.imread(p)
    for _ in off:yield cv.resize(im,size,interpolation=cv.INTER_AREA)
    return
 cap=cv.VideoCapture(p,cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
 if not cap.isOpened():raise ValueError(p)
 rate=cap.get(5);prev=-100
 for k in off:
    t=max(0,round((o+k*(h-o)/(b-a))*rate/60))
    if prev<0 or t-prev>36 or t<=prev:
        if t!=0 or prev>=0:cap.set(1,t)
    else:
        for _ in range(t-prev-1):cap.grab()
    prev=t
    ok,m=cap.read()
    if not ok:
        cap.set(1,max(0,round(cap.get(7))-2));ok,m=cap.read()
    if not ok:raise ValueError((i,t,p))
    yield cv.resize(m,size,interpolation=cv.INTER_AREA)
 cap.release()
def sheet(data,n,base,W=160,label=True):
 H=round(W*9/16);frames=[]
 for i,r in data:
    offs=list(r)
    a,b=rows[i][1:3]
    for k,pix in zip(offs,grab(i,offs,(W,H))):
        lbl=str(i)+' '+tc(a+k) if label else str(i)
        cv.putText(pix,lbl,(1,11),0,.36,(0,0,0),3,cv.LINE_AA)
        cv.putText(pix,lbl,(1,11),0,.36,(255,255,255),1,cv.LINE_AA)
        frames.append(pix)
 while len(frames)%n:frames.append(frames[-1]*0)
 cv.imwrite(base+'.jpg',np.vstack([np.hstack(frames[k:k+n])for k in range(0,len(frames),n)]),[cv.IMWRITE_JPEG_QUALITY,89])
def series(seq,n=5,num=5,width=196,name='detail'):
 sheet([(i,np.linspace(0,rows[i][2]-rows[i][1]-1,num).astype(int)) for i in seq],n,name,width)
def absolute(a,b,inc,name='exact',n=5,width=192):
 seq=[]
 for i,(_,x,y,*_) in enumerate(rows[:428]):
    times=[a+k-x for k in range(0,b-a,inc) if x<=a+k<y]
    if times:seq.append((i,times))
 sheet(seq,n,name,width)
if __name__=='__main__':
 import ctypes
 ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
 for start in range(0,428,64):
    parts=[]
    for j in range(start,min(start+64,428)):
        d=rows[j][2]-rows[j][1]
        parts.append((j,[int(d*.25),int(d*.78)]))
    sheet(parts,10,'all'+str(start),126,False)
    print(start,flush=True)
