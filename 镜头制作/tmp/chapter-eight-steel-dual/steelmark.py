from pathlib import Path
import sys
W=Path(__file__).resolve().parent
sys.path.insert(0,str(W.parent/'chapter-eight-slow-gel'))
from overhead import *
import lowdata
from scipy.interpolate import PchipInterpolator, CubicHermiteSpline
data=W.parent/'chapter-eight-steel-mark'
with np.load(data/'topology.npz') as d:
 tri,ref,times=d['tri'],d['ref'],d['times']
@lru_cache(4)
def state(i):
 with np.load(data/f's{i}.npz') as d:return tuple(d[k] for k in ['q','v','fields','center','speed'])
centers=[];vel=[]
for i in range(len(times)):
 with np.load(data/f's{i}.npz') as z:
    centers.append(z['center'][0]);vel.append(z['speed'][0])
track=CubicHermiteSpline(times,centers,vel)
samples=sorted([*times,*[j/600 for j in range(41,70) if j%10]])
stereo.manifests[1]=dict(samples=samples)
def moment(t):
 i=np.searchsorted(times,t,side='right')-1
 q,v,f,*_=state(i)
 if times[i]==t:return q,f
 Q,V1,F,*_=state(i+1)
 dt=times[i+1]-times[i];s=(t-times[i])/dt;r=1.-s
 return mix(q,Q,s*s*(3.-2*s))+dt*s*r*(r*v-s*V1),mix(f,F,s)
exec(inspect.getsource(lowdata.tree).replace('pos[:,:3,:3]', 'pos[:,:,:3]'))
spec=lowdata.code
exec(spec[spec.index('def intrinsic('):spec.index('def hierarchy(')].replace('    times=np.broadcast_to','    fields[...,2]=np.repeat(np.stack([field0[owner,1],field1[owner,1]],axis=1),3,axis=1)\n    times=np.broadcast_to'))
origPacket=stereo.packet
@lru_cache(2)
def steel(j):
 t0,t1=samples[j:j+2]
 q0,f0=moment(t0);q1,f1=moment(t1)
 rec=atlas_records(q0,q1,tri,ref,f0,f1,np.arange(len(tri)),geom,t0,t1,mouths)
 rec[3][:,:,3]=rec[2][:,:,1]
 treebuf,sort,roots=tree(rec[0],rec[4])
 return dict(roots=roots,start=t0,end=t1),[memoryview(np.ascontiguousarray(b,dtype='f4')).cast('B') for b in (treebuf,rec[0][sort],rec[1][sort],rec[3][sort])]
stereo.packet=lambda c,j: steel(j) if c==1 else origPacket(c,j)
orig=stereo.shader
def forge():
 s=orig().replace('(uv.x+.5-2.*border)*rightDir','uv.x*rightDir')
 # When a tangent chord starts exactly at the seam, factor out the
 # already processed root f=0. Solve v+f(A+f(B+fC)) without squaring v.
 s=s.replace('float pgDenseTurn(','''float seamRoot(float v,float A,float B,float C){
   float f=-v/A;
   float y=v+f*(A+f*(B+f*C)),dy=A+f*(2.*B+3.*f*C);
   return f-y*dy/(dy*dy-y*(B+3.*f*C));
 }
 float pgDenseTurn(''').replace('if(d==0.){','''if(d==0.){
   if(v*edge<0. && A*edge>0. && abs(v)<.01*abs(A)) {
      float f=seamRoot(v,A,B,C);
      if(f>0. && f<=1.)return f;
   }''').replace('float orient=sign(edge),d=', '''if(q==edge && v*edge<0. && A*edge>0. && abs(v)<.01*abs(A))return seamRoot(v,A,B,C);
 float orient=sign(edge),d=''')
 s=s.replace('float vm=0.;','float vm=0.,plastic=0.,restHeight=0.;uniform float stressMax, strainEdge;')
 s=s.replace('vm=mix(fields[i].y,fields[i+3].y,stressPhase);','''vm=mix(fields[i].y,fields[i+3].y,stressPhase);
      plastic=mix(fields[i].z,fields[i+3].z,stressPhase);
      restHeight=k*fields[i].w+v*fields[i+1].w+w*fields[i+2].w;''')
 return s.replace('float u=vm/4500.;','float u=restHeight<strainEdge?plastic/.15:vm/stressMax;')
stereo.shader=forge
exec(inspect.getsource(colorbar).replace('@lru_cache(1)','@lru_cache(2)').replace('def colorbar():','def legend(strain):').replace("'von Mises 应力（kPa）'","('等效塑性应变（%）' if strain else 'von Mises 应力（MPa）')").replace("['0','1.5','3.0','4.5']","(['0','5','10','15'] if strain else ['0','120','240','360'])"))
lines=['方块：连续介质（钢）','边长：0.88 m','密度 ρ：7850 kg/m³','杨氏模量 E：210 GPa','剪切模量 μ≈80.8 GPa','体积模量 K：175 GPa','屈服强度 σᵧ：235 MPa','硬化模量 H：1 GPa','损伤起始应变 ε₀：12%','断裂能 G𝒇：50 kJ/m²','初速：3 m/s','方向：门外径向向内']
def titles(im,k,strain):
 temp=im.copy()
 params_low(temp,2432,.09,0)
 im.paste(temp.crop((0,0,400,407)),(0,0))
 if k<24:
    im.paste(Image.blend(temp.crop((0,407,400,860)),im.crop((0,407,400,860)),e(k,0,24)),(0,407))
    paste(im,colorbar(),(9,20),1-e(k,0,24))
 if k>47:
    for j,line in enumerate(lines):
        paste(im,prev.ink(line,j!=1 and k<83),(13,413+32*j+8*(j>=10)),e(k,47,70))
    paste(im,legend(False),(9,20),e(k,47,70))
    if strain>0:paste(im,legend(True),(9,834),strain)
clocksteel=PchipInterpolator([0,50,130,209,244,277,329,359,402,470,546,650],[-.36,-.30,-.205,-.086,0.,4/60,5/60,.10,.155,.239,.332,.66])
def rigSteel(k,t):
 cx=2.-(track(t) if t>=0 else 2.73-3*t)
 start=e(k,16,86)
 rotate=e(k,87,239)
 late=e(k,501,646)
 yaw=rotate*.56+.35*e(k,321,465)+.23*e(k,440,549)-late*.31
 tilt=rotate*1.18+.24*e(k,339,546)-late*.32
 half=mix(1.36,1.66,start)-.55*e(k,123,270)-.36*e(k,338,481)+.93*late
 tangent=mix(size/4.3,.55,start)+.16*rotate
 aim=edge+mix(head(323)-edge-V([0.,4.3,0.]),V([cx*.71+.018,0.,.04]),start)
 aim=mix(aim,edge+V([cx+.44,0.,.0]),rotate)
 aim[0]+=late*.28+e(k,550,645)*(.23+cx*-1.-1.45)-.15*rotate*(1-e(k,340,448))
 offset=V([sin(yaw)*sin(tilt),cos(tilt),cos(yaw)*sin(tilt)])
 right=V([cos(yaw),0.,-sin(yaw)])
 return aim+offset*(half/tangent),-offset,right,math.degrees(2*math.atan(tangent))
def film(k,cam):
 t=float(clocksteel(k))
 strain=e(k,432,450)
 cam.p['stressMax'].value=4500. if k<24 else 360e6
 cam.p['strainEdge'].value=-.44*(1.-strain)
 pose=rigSteel(k,t)
 c=0 if k<24 else 1
 if not c:t=393/60
 alpha=1-e(k,0,24) if not c else e(k,65,90)
 rgb,st=cam.view(pose,head(323),size,0.,c if alpha>0 else -1,t)
 if 0<alpha<1:
    bare,ss=cam.view(pose,head(323),size,0.,-1,t)
    rgb=cv2.addWeighted(rgb,alpha,bare,1-alpha,0.)
    st=np.maximum(st,ss)
 im=Image.fromarray(rgb)
 titles(im,k,strain)
 return im,st
def trial(keys):
 cam=Scene(1)
 sheet=Image.new('RGB',(1440,270*((len(keys)+2)//3)))
 for j,k in enumerate(keys):
    im,st=film(k,cam)
    print(k,st,flush=True)
    im.save(W/f't{k}.jpg',quality=96)
    sheet.paste(im.resize((480,270)),(480*(j%3),270*(j//3)))
 sheet.save(W/'trial.jpg',quality=94)
if __name__=='__main__':
 trial(list(map(int,sys.argv[1:])) or [0,50,97,185,268,310,329,352,370,395,415,438,465,510,560,580,610,650])
