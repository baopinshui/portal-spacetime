import math
from PIL import Image,ImageDraw,ImageChops
import numpy as np
def unit(x): return np.array(x)/np.linalg.norm(x)
eye=np.array([-3.7,-9.5,3.05]); target=np.array([-3.27,-.9,1.25])
f=unit(target-eye);r=unit(np.cross(f,[0,0,1]));up=np.cross(r,f)
n=unit([-.17,-.985,0]);u=np.array([-n[1],n[0],0]);z=np.array([0.,0.,1.]);cube=np.array([-4.5,-.32,.70])
def proj(p):
 d=p-eye
 return tuple([960,540]+540/math.tan(math.radians(16))/np.dot(f,d)*np.array([r@d,-up@d]))
box=Image.new('1',(1920,1080));draw=ImageDraw.Draw(box)
for a,b,c in [(u,n,z),(n,z,u),(z,u,n)]:
 for s in [-1,1]:
  draw.polygon([proj(cube+.46*(s*a+h*b+k*c)) for h,k in [(-1,-1),(-1,1),(1,1),(1,-1)]],fill=1)
for k in [189,500,850,1262,1518]:
 t=382+.028*k+(1-.028)*18
 centre=np.array([-4.5,-.32,1.278])+n*(-2.03+.0165*(t-105-18))
 aperture=Image.new('1',box.size)
 ImageDraw.Draw(aperture).polygon([proj(centre+1.18*(u*math.cos(a)+z*math.sin(a))) for a in np.linspace(0,math.tau,240)],fill=1)
 print(k, round(100*np.asarray(ImageChops.logical_and(box,aperture)).sum()/np.asarray(box).sum(),1))
