import json,sys
from math import *
from pathlib import Path
C=299792458
def mouth(x,y,z,ang,s):
 a=radians(ang)
 return dict(center=[x,y,z],basis=[[cos(a),0,-sin(a)],[0,1,0],[sin(a),0,cos(a)]],velocity=[0,0,0],clock=0,unitC=C,weylScale=s)
def cam(x,y,z,yaw,pitch,fov,k=0):
 a=radians(yaw);b=radians(pitch)
 return dict(fov=fov,camera=dict(mode='static',state=dict(chart=0,q=[x,y,z],ruler=1),coordinateTime=k/60*C,forward=[cos(b)*sin(a),sin(b),-cos(a)*cos(b)],up=[-sin(b)*sin(a),cos(b),sin(b)*cos(a)],properTime=k/60,speed=1))
def obj(name,shape,xyz,r,col):
 return dict(id=name,name=name,type=shape,chart=0,pair=0,position=xyz,size=[r,r,r],angles=[0,0,0],color=col,velocity=[0,0,0],style=0,time=0,proper=0)
def save(views):
 mouths=[mouth(-2.43,0,.28,31,1),mouth(2.66,-.26,-.25,-33,.5)]
 objs=[obj('ground','plane',[0,-3.5,0],1.5,[1,1,1])]
 cfg=dict(params=dict(R=2,a=.09,h=.18/pi),mouths=mouths,objects=objs,camera=next(x['camera'] for x in views if x),settings=dict(lightSpeed=C,fov=70,rayMode=0,rayMix=0,doppler=True,colorShift=True,transferEnabled=False,brightnessMin=.25,brightnessMax=4,exposure=1.5,budget=1280,step=.08,fogDistance=0,debug=0,dynamicScale=1,timeScale=1))
 Path('external.json').write_text(json.dumps(dict(cfg=cfg,views=views)))
if __name__=='__main__':save([cam(0,3.5,8,0,-23,72),cam(-1,3.4,8,6,-22,68),cam(0,1.8,16,0,-8,91),cam(3,3.8,8,-18,-23,64)])
