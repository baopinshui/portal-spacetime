from pathlib import Path
from math import pi,cos,sin,tan,atan
import numpy as np,sys,json,time
p=Path(__file__).resolve().parent
root=p.parents[1]
scratch=Path((p/'scratch.txt').read_text('utf8'))
scene=json.loads((p.parent/'chapter-eight-soft-turn/v33-724.json').read_text('utf8'))
A,B=scene['mouths']
camera=scene['camera']
C=299792458
H=.91
V=.72
a=scene['params']['a']
exitA=208
shrink=216
peak=297
stop=peak
cube=dict(id='dust',name='方块',type='box',chart=0,pair=0,size=[H]*3,angles=[31,0,0],color=[.86666667,.656,.212],style=0,proper=0,time=0,velocity=[0,0,0])
def ease(k,l,r):
 u=min(1,max(0,(k-l)/(r-l)))
 return u**3*(10+u*(6*u-15))
def launch(k):
 u=(k-52)/30
 if u<0:return 67
 if u>1:return k
 return 67+30*u**4*(2.5+u*(u-3))
def distance(k):return H-a+(exitA-launch(k))*V/60.
def unit(k):return .87+.13*cos(pi*max(k-shrink,0)/(peak-shrink))
def pose(k):
 w=ease(k,10,218)
 pitch=-atan(2.32*w/6.65)-.043*ease(k,17,68)*(1-ease(k,75,179))
 yaw=atan(camera['forward'][0]/-camera['forward'][2])+.048*w
 cp=cos(pitch);sp=sin(pitch);cy=cos(yaw);sy=sin(yaw)
 axes=[[cy,0,sy],[-sy*sp,cp,cy*sp],[sy*cp,sp,-cy*cp]]
 q=np.array(camera['state']['q'])+np.array([-.56,2.32,.24])*w+np.array([0,.14,.82])*ease(k,12,69)*(1-ease(k,82,210))
 fov=84.4+3.4*w
 cam={**camera,'state':dict(chart=0,q=q.tolist(),ruler=1),'E':[[0,*ax] for ax in axes],'U':[1,0,0,0],'forward':axes[-1],'up':axes[1],'coordinateTime':0,'properTime':k/60*C}
 return cam,fov
def project(cam,fov,v):
 axes=np.array(cam['E'])[:,1:]
 x,y,d=axes@(np.array(v)-cam['state']['q'])
 return np.array([960,540])+960/tan(fov*pi/360)*np.array([x,-y])/d
def timeline(key):
 # Brake on the instant the leading surface reaches the outside of B.
 if key<=278:return key
 if key>=316:return peak
 u=(key-278)/38.
 return key-38*u**4*(2.5+u*(u-3))
def frame(k):
 cam,fov=pose(k)
 t=exitA+2*(k-peak)
 center=project(cam,fov,B['center'])
 return dict(k=k,camera=cam,fov=fov,center=center.tolist(),z=distance(k),fromB=distance(t),Bphase=t,epoch=(k+exitA-2*peak)/60,later=distance(.5*k+peak-.5*exitA),speed=V*ease(k,52,82),fade=ease(k,38,71),rad=unit(k),sec=(k-shrink)/60,period=2*(peak-shrink)/60,offset=((exitA-shrink)*.5-(peak-shrink))/60,info=k in [0,94,194,220,260,297])
def job(name,idx,w=800,ss=1):
 idx=list(idx)
 dst=p/'job.json'
 assert not dst.exists() and not (p/(name+'.job')).exists()
 (p/(name+'.json')).write_text(json.dumps(dict(cube=cube,frames={str(k):frame(timeline(k) if name=='brake' else k) for k in idx}),separators=(',',':')),'utf8')
 (p/'waiting.json').write_text(json.dumps(dict(id=name,frames=idx,w=w,ss=ss)),'utf8')
 (p/'waiting.json').rename(dst)
def path(name,k):return scratch/name/('%04d.png'%k)
def montage(name,indices,cols=3,w=464):
 from PIL import Image
 h=w*9//16
 img=Image.new('RGB',(w*cols,h*((len(indices)+cols-1)//cols)))
 for i,k in enumerate(indices):
  with Image.open(path(name,k)) as im:img.paste(im.resize((w,h)),(i%cols*w,i//cols*h))
 img.save(name+'.jpg',quality=96)
if __name__=='__main__':
 idx=[0,36,64,94,165,194,214,220,243,260,276,297]
 if sys.argv[1]=='sample':montage(sys.argv[2],idx)
 else:job(sys.argv[1],idx)
