from pathlib import Path
import json, math, sys
import numpy as np
from scipy.optimize import brentq
from scipy.integrate import quad
from scipy.interpolate import CubicHermiteSpline
from scipy.spatial.transform import Rotation, Slerp
from userphysics import w,ref,axes,loc,vel,entryLocal,hit,U,velocity,propagate,tide_face,deriv
from model import go
oldbase=w.parent/'chapter-six-horizon-blur'
old=json.loads((oldbase/'full/scene.json').read_text('utf8'))['last']
cfg=json.JSONDecoder().raw_decode((w.parent/'chapter-six-rim-speed/uniform/scene.html').read_text('utf8').rsplit('const {cfg,route,aim}=',1)[1])[0]['cfg']
B=np.array(cfg['mouths'][1]['center']);ax=np.array(cfg['mouths'][1]['basis'])
T0=old['T'];q0=np.array(old['q']);refQ=B+ax.T@loc;vend=ax.T@vel
f,r=propagate();star=r.y[-1,-1];meff=np.hypot(1,U[1:]@axes[1])
p2=np.array([-U[1:]@axes[0],-U[1:]@axes[2]])/meff;vv=np.linalg.norm(p2)/np.hypot(1,np.linalg.norm(p2));py=U[1:]@axes[1]
plane=go(x0=-hit[0],v=vv,tan=-p2[0]/p2[1],tmax=9.0)[0][1]
def norm(x):return x/np.linalg.norm(x)
def frame_matrix(rest,b):
    G=np.hypot(1,np.linalg.norm(b));return np.column_stack((rest@b,rest+np.outer(rest@b,b)/(1+G)))
P=np.vstack((-axes[0],axes[1],-axes[2]));Ue=P@U[1:];E0=np.array(ref['camera']['E'])
rest0=(E0[:,1:]-np.outer(E0[:,0],U[1:])/(1+U[0]))@P.T
def base_rest(t):
    x,s,ph,lg,tau,al=plane.sol(t);g=np.exp(lg);p=np.sqrt(np.expm1(2*lg));dn=np.array([np.cos(ph),0,np.sin(ph)]);mn=np.array([-dn[2],0,dn[0]]);ey=np.array([0.,1.,0.])
    a=(g+meff)/(1+meff*g);b=py*p/(1+meff*g);nrest=a*dn-b*ey;yrest=b*dn+a*ey
    return np.array([-np.sin(al)*nrest+np.cos(al)*mn,yrest,np.cos(al)*nrest+np.sin(al)*mn])
mix=rest0@base_rest(0).T
def face_event(t):
    z=f.sol(t);lg=z[6];g=np.exp(lg);q=z[[0,2,1]];p=z[[3,5,4]]*g;rest=mix@base_rest(t)
    return dict(c=2,q=q.tolist(),U=[g,*p],E=frame_matrix(rest,p).tolist(),rest=rest.tolist())
def blend(a):
    a=np.clip(a,0,1);return a**3*(10+a*(-15+6*a))
bridge=14;entry=bridge+entryLocal;target=refQ-q0;T0=old['T']
def exterior(t):
    u=min(t/bridge,1);k=u**3*(-4+7*u-3*u*u);g=u*u*(-12+28*u-15*u*u);e=blend(u);ed=30*u*u*(1-u)**2
    pos=q0+target*e+bridge*vend*k+max(0,t-bridge)*vend;v=target*ed/bridge+vend*g
    return pos,v
def rate(t):
    _,v=exterior(t);return np.sqrt(1-v@v)
tauBridge=quad(rate,0,bridge)[0];tauEntry=tauBridge+entryLocal/U[0];tauStar=tauEntry+star
restWorld=(E0[:,1:]-np.outer(E0[:,0],U[1:])/(1+U[0]))@axes.T@ax
restOld=np.array(old['E'])[:,1:]
slerp=Slerp([0,1],Rotation.from_matrix([np.diag([1,1,-1])@z for z in [restOld,restWorld]]))
def ext_event(t):
    pos,v=exterior(t);g=1/np.sqrt(1-v@v);p=g*v;e=blend(t/bridge);rest=np.diag([1,1,-1])@slerp(e).as_matrix()
    tau=quad(rate,0,min(t,bridge))[0]+max(0,t-bridge)/U[0]
    return dict(c=0,T=T0+t,q=pos.tolist(),U=[g,*p],E=frame_matrix(rest,p).tolist(),rest=rest.tolist(),tau=tau,dt=t,logT=None,logRem=np.log10(tauStar-tau),terminal=False,fov=84.669568108107+(110-84.669568108107)*e)
N=1372;K=1317;entryK=430;power=1.73
exteriorClock=CubicHermiteSpline([-1,213,entryK],[0,bridge,entry],[.024,.105,star*power/(K-entryK)*U[0]])
def native(t):
    row=face_event(t);strength=tide_face(f.sol(t));row.update(T=T0+entry+t+cfg['mouths'][1]['clock'],fov=110,dt=entry+t,tau=tauEntry+f.sol(t)[7],logT=np.log10(strength) if strength>0 else None,terminal=False)
    return row
def by_rem(rem):
    return brentq(lambda t:star-f.sol(t)[-1]-rem,0,8.5,xtol=1.e-13)
def frame(k):
    if k>=K:return dict(terminal=True,tau=tauStar,dt=None)
    if k<entryK:return ext_event(float(exteriorClock(k)))
    rem=star*((K-k)/(K-entryK))**power;t=0 if k==entryK else by_rem(rem)
    row=native(t);row['logRem']=np.log10(rem);return row
def write_scene(rows,name,meta=None):
    dat=dict(rows=rows,entry=entry,tauStar=tauStar,endk=K,**(meta or {}))
    s=(w/'trend.html').read_text('utf8');i=s.rindex('  const data=');j=s.index('};\n})();\nsyncParameters();',i)
    key='  const data=';script=(w/'shot.js').read_text('utf-8-sig').replace('/* ROUTE */',json.dumps(dat,separators=(',',':'),allow_nan=False)).replace('settings.fov=360*Math.atan(960/1054)/Math.PI','settings.fov=r.fov??(360*Math.atan(960/1054)/Math.PI)').replace('(k-190)/210','(r.yawFrac??((k-190)/210))').replace('window.viewYaw??-48','window.viewYaw??-52')
    (w/(name+'.html')).write_text(s[:i]+script+s[j:],'utf8')
    (w/(name+'.cjs')).write_text((w/'side.cjs').read_text().replace("'scene.html'",repr(name+'.html')).replace("'--yaw=-48'","'--yaw=-52'"),'utf8')
    return dat
if __name__=='__main__':
    import build
    rems=[.01,.001,.0001,.00003,.00001,.000003,.000001,.0000003,.0000001,.00000003,.00000001]
    rows=[ext_event(0)];comparison=[]
    for rem in rems:
        row=native(by_rem(rem));row['yawFrac']=1;rows.append(row)
        t=brentq(lambda t:build.star-build.get(t)[1][4]-rem,0,6)
        c,q,p,rest,lg,localTau=build.event(t)
        alt=dict(q=q,U=[np.exp(lg),*p],E=frame_matrix(rest,p).tolist(),rest=rest.tolist(),T=T0+build.entry+t+cfg['mouths'][1]['clock'],c=c,tau=0,terminal=False,yawFrac=1,fov=110)
        rows.append(alt);comparison.append([rem,t,by_rem(rem)])
    write_scene(rows,'compare');print('tail',tauEntry,tauStar,comparison)
