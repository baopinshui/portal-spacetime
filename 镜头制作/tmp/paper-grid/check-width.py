from pathlib import Path
import cv2,numpy as np
d=Path('tmp/paper-grid');k=185
def gray(p):
 c=cv2.VideoCapture(str(p));c.set(1,k);ok,img=c.read();assert ok;c.release();return cv2.cvtColor(img,cv2.COLOR_BGR2GRAY).astype(float)
a=gray('剪辑/视频/第一节_静态观者与三速同时出发.mp4');b=gray(d/'observers/fixed.mp4')
eye=np.array([-.63+.09*k/464,1.90,1.52]);aim=np.array([.03,-.60,.12]);f=(aim-eye);f/=np.linalg.norm(f);r=np.cross(f,[0,0,1.]);r/=np.linalg.norm(r);u=np.cross(r,f)
def project(p):
 delta=p-eye;s=540/np.tan(np.deg2rad(24))/(delta@f);return np.c_[960+s*(delta@r),540-s*(delta@u)]
def line(g,x):
 # Sample between the seven transverse grid lines.
 t=np.array([.12,.27,.60,.81,1.03,1.27]);p=np.c_[np.full_like(t,x),-1+.41*np.cos(t),.045+.41*np.sin(t)]
 xy=np.round(project(p)).astype(int);strength=[]
 for i,j in xy:
  ls=g[j,i-18:i+19];bg=(ls[0]+ls[-1])*.5;strength.append(np.maximum(0,bg-ls[4:-4]).sum())
 return round(float(np.median(strength)),1)
step=(4*1.55+2*np.pi)/64
print('neighbor,closing,neighbor; original,corrected',*[([line(g,i*step) for i in [-1,0,1]]) for g in [a,b]])
