from math import *
from pathlib import Path
import numpy as np,json
prev=Path('../chapter-eight-timelike')
original=json.loads((prev/'poses.json').read_text('utf8'))
p=original[-1]
R=5.86
phi=radians(247.5)
Y=np.array([cos(phi),sin(phi),0.])
X=np.array([Y[1],-Y[0],0.])
Z=np.array([0.,0.,1.])
O=Y*R
def world(x,y,z):
 return O+X*x+Y*y+Z*z
def local(v):
 return np.array([X,Y,Z])@(np.array(v)-O)
def axes(yaw,pitch):
 co,si=cos(yaw),sin(yaw)
 return [si,-co,0.,-co*sin(pitch),-si*sin(pitch),cos(pitch),co*cos(pitch),si*cos(pitch),sin(pitch)]
def look(pos,target):
 d=np.array(target)-pos
 return axes(atan2(d[1],d[0]),atan2(d[2],hypot(*d[:2])))
def view(x,y,z,w,aim=(0,-.2,1.83)):
 e=world(x,y,z)
 return dict(p,eye=e.tolist(),basis=look(e,world(*aim)),hfov=w,scale=1.,p=[0.,0.,0.])
if __name__=='__main__':
 for k in [400,435,450,470,490,505,520,530,550,570,600,672]:
    m=original[k];print(k,local(m['eye']).round(3),m['eye'][:2],hypot(*m['eye'][:2]),hypot(*m['p'])/hypot(1,*m['p']))
 print('chair',local(p['chair']['pos']))
 poses=[view(x,y,h,w) for x,y,h,w in [(-2.7,-2.1,3.25,85),(-2.,-2.1,3,92),(-1.5,-1.95,2.76,95),(-1.75,-1.65,2.8,83),(-2.4,-1.3,2.9,84),(-2.8,1.7,3.15,89),(-1.8,2.0,2.9,96),(-1.5,-2.2,3.14,78),(1.4,-2.1,2.87,84)]]
 poses+=[original[i] for i in [436,471,500]]
 Path('samples.json').write_text(json.dumps([[v] for v in poses]))
