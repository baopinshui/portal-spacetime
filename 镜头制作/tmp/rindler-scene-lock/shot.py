from build import *
from math import cos,sin,tan,radians
import os,subprocess as sp,time
VERT="""#version 430
void main(){gl_Position=vec4(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.,0.,1.);}
"""
def unit(x):return x/np.linalg.norm(x)
class Shot:
 def __init__(self,w=960):
    self.w=w;self.h=w*9//16
    ctx=self.ctx=gl.create_standalone_context(require=430)
    p=self.p=ctx.program(vertex_shader=VERT,fragment_shader=source())
    self.va=ctx.vertex_array(p,[])
    self.mat=ctx.texture((18,16),4,data=bodies().tobytes(),dtype='f4')
    self.fbo=ctx.framebuffer([ctx.texture((w,self.h),4,dtype='f1'),ctx.texture((w,self.h),4,dtype='f4')])
    self.fbo.use();self.mat.use(0)
    p['uObjects'].value=0
    p['uProperStages'].value=4
    p['budget'].value=2048
    p['uResolution'].value=(w,self.h)
    p['uStep'].value=.006
    self.pose()
 def pose(self,eye=(-13.35,.4,9.6),pitch=6,fov=103,yaw=0):
    p=self.p
    p['camera'].value=eye
    f=math.atan2(-8.9-eye[0],eye[2])+radians(yaw)
    forward=np.array([sin(f)*cos(radians(pitch)),sin(radians(pitch)),-cos(f)*cos(radians(pitch))])
    right=unit(np.cross(forward,[0.,1.,0.]))
    p['uTanHalfFov'].value=tan(radians(fov/2))
    p['forward'].value=tuple(forward);p['rightDir'].value=tuple(right);p['upDir'].value=tuple(np.cross(right,forward))
 def shoot(self,t,jitter=(0,0)):
    self.p['time5'].value=t*5.;self.p['jitter'].value=jitter
    self.va.render(vertices=3)
 def capture(self):return np.frombuffer(self.fbo.read(components=3,alignment=1),np.uint8).reshape(self.h,self.w,3)[::-1]
 def report(self):
    d=np.frombuffer(self.fbo.read(components=4,attachment=1,dtype='f4'),np.float32).reshape(self.h,self.w,4)[::-1]
    return d
 def still(self,t,name):
    self.shoot(t)
    pic=self.capture();d=self.report()
    Image.fromarray(pic).save(here/(name+'.jpg'),quality=96,subsampling=0)
    print(name,'T',t,'bad',np.bincount(d[:,:,0].astype(int).ravel()).tolist(),'max hits/err/D',d.max(axis=(0,1))[1:],'min D',d[:,:,3].min(),flush=True)
    if np.any(d[:,:,0]):print(np.argwhere(d[:,:,0])[:3],flush=True)
if __name__=='__main__':
 s=Shot()
 for i,t in enumerate([-5,1.5,3,4.99,7,10,15]):s.still(t,'try'+str(i))


