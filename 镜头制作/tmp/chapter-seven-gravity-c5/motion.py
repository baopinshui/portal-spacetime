import json
from math import atan2, asin, degrees, cosh, sinh, hypot, asinh
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

w = Path(__file__).resolve().parent
root = w.parents[1]
base = json.loads((root / '剪辑/分镜/无限下落/第七节_无限下落_上下门初态.scene.json').read_text('utf8'))
G, C, R = 1., 5., base['params']['R']
floor = next(o['position'][1] for o in base['objects'] if o['id'] == 'ground')
clearance = .02
radius = base['params']['a']
count = 621


def smooth(k, a, b):
    t = np.clip((k-a)/(b-a), 0, 1)
    return float(t**3 * (10+t*(-15+6*t)))


def seam(k):
    return round(1920 - 960*smooth(k,114,191) - 960*smooth(k,374,555))


from scipy.integrate import cumulative_trapezoid

A0=base['mouths'][0]['center'][1]
H=8.
rise=.4
sample=np.linspace(0,rise,801)
u=sample/rise
eta_r=rise/C*(2.5*u**4-3*u**5+u**6)
boost_end=eta_r[-1]
t_end=cumulative_trapezoid(np.cosh(eta_r),sample,initial=0)
y_end=A0+C*cumulative_trapezoid(np.sinh(eta_r),sample,initial=0)
ct_origin=C*t_end[-1]-25*sinh(boost_end)
horizon=y_end[-1]-25*cosh(boost_end)
params=dict(base['params'],h=2*radius/np.pi)
near=np.array(base['camera']['state']['q'])
grid=np.arange(-10,20.001,1/80)
falls=json.loads((w/'falls.json').read_text('utf8'))
ids={o['id']:o for o in base['objects']}
fixed_ids={'ground','platformB','box1','box2'}


def acceleration_keys(side):
    off=side*H
    s=np.linspace(0,rise,5)
    rapid=np.interp(s,sample,eta_r)
    tau=s+off/C*rapid
    acc=np.array([smooth(i,0,rise) for i in s])
    acc=acc/(1+off*acc/C**2)
    if side:
        # Match the integral of proper acceleration (rapidity) exactly across onset.
        acc[2]+=(C*boost_end-np.trapezoid(acc,tau))/((tau[3]-tau[1])/2)
    else:
        tau=tau[[0,-1]];acc=acc[[0,-1]]
    end_tau=17+off/C*(boost_end+(17-rise)/C)
    direction=1-2*side
    return [dict(tau=float(t*C),a=[0,0,float(direction*a/C**2)]) for t,a in zip([*tau,end_tau,end_tau+.5],[*acc,acc[-1],0])]


def origin(s):
    s=np.asarray(s)
    rapid=np.where(s<=0,0,np.where(s<rise,np.interp(s,sample,eta_r),boost_end+(s-rise)/C))
    T=np.where(s<=0,s*C,np.where(s<rise,C*np.interp(s,sample,t_end),ct_origin+25*np.sinh(rapid)))
    Y=np.where(s<=0,A0,np.where(s<rise,np.interp(s,sample,y_end),horizon+25*np.cosh(rapid)))
    return T,Y,rapid


def world(s,local):
    T,Y,eta=origin(s)
    local=np.asarray(local)
    z=local[...,1]-A0
    return np.stack((T+z*np.sinh(eta),local[...,0],Y+z*np.cosh(eta),local[...,2]),axis=-1)


def norm(v):return v/np.linalg.norm(v)


def boost(vec,beta):
    beta=np.asarray(beta)
    b2=beta@beta
    if b2==0:return np.array(vec,float)
    gamma=1/np.sqrt(1-b2)
    t=vec[0];x=np.asarray(vec[1:]);d=x@beta
    return np.r_[gamma*(t+d),x+(gamma*t+gamma*gamma*d/(1+gamma))*beta]


def basis_angles(B):
    return [degrees(atan2(B[2,0],B[2,2])),degrees(asin(float(np.clip(-B[2,1],-1,1)))),degrees(atan2(B[0,1],B[1,1]))]


def blend(a,b,f):return np.asarray(a)*(1-f)+np.asarray(b)*f


def camera(eye,direction,eta,ct,s):
    d=norm(direction);r=norm(np.cross(d,[0,1,0]));up=np.cross(r,d)
    b=np.array([0,np.tanh(eta),0])
    return dict(state=dict(chart=0,pair=0,q=eye.tolist()),forward=d.tolist(),up=up.tolist(),
                mode='free' if eta else 'static',U=boost([1,0,0,0],b).tolist(),
                E=[boost(np.r_[0,v],b).tolist() for v in [r,up,d]],coordinateTime=float(ct),properTime=float(s*C))


class History:
    def __init__(self,key):
        self.key=key
        release=.35
        idx=np.clip(np.rint((grid-release)*80).astype(int),0,len(falls)-1)
        raw=[falls[i][key] for i in idx]
        self.pos=np.array([d[0] for d in raw])
        self.quat=np.array([d[1] for d in raw])
        self.vel=np.array([d[2] for d in raw])
        self.vel[grid<release]=0
        # Keep interpolation continuous through quaternion sign changes.
        signs=np.r_[1,np.cumprod(np.where((self.quat[:-1]*self.quat[1:]).sum(axis=1)<0,-1,1))]
        self.quat*=signs[:,None]
        self.X=world(grid,self.pos)
        lapse=1+(self.pos[:,1]-A0)/25*np.where(grid<rise,np.array([smooth(x,0,rise) for x in grid]),1)
        self.proper=cumulative_trapezoid(np.sqrt(lapse**2-(self.vel*self.vel).sum(axis=1)/C**2),grid,initial=0)+grid[0]

    def event(self,i):
        s=grid[i];_,_,eta=origin(s)
        lapse=1+(self.pos[i,1]-A0)/25*smooth(s,0,rise)
        b=self.vel[i]/(lapse*C)
        outer=[0,np.tanh(eta),0]
        U=boost(boost([1,0,0,0],b),outer)
        B=Rotation.from_quat(self.quat[i]).as_matrix().T
        E=[boost(boost(np.r_[0,d],b),outer) for d in B]
        return U,np.array(E)

    def retarded(self,observer):
        # Monotone arrival times on the timelike worldline, interpolated inside the solved step.
        arrivals=self.X[:,0]+np.linalg.norm(self.X[:,1:]-observer[1:],axis=1)
        return float(np.interp(observer[0],arrivals,grid))

    def pose(self,s):
        n=np.clip((s-grid[0])*80,0,len(grid)-1-1.e-7)
        i=int(n);f=n-i
        p=blend(self.pos[i],self.pos[i+1],f)
        X=world(s,p)
        U,E=self.event(i)
        return X,U,E,float(blend(self.proper[i],self.proper[i+1],f))


def apparent(observer,point,eta):
    pos=np.broadcast_to(point,(len(grid),3))
    X=world(grid,pos)
    arrivals=X[:,0]+np.linalg.norm(X[:,1:]-observer[1:],axis=1)
    s=np.interp(observer[0],arrivals,grid)
    light=world(s,point)-observer
    return norm(boost(light,[0,-np.tanh(eta),0])[1:])


def build():
    histories={k:History(k) for k in falls[0] if k not in fixed_ids}
    main=[dict(m,motion=dict(mode='once',reference=0,keys=acceleration_keys(j)),unitC=C) for j,m in enumerate(base['mouths'][:2])]
    data={'L':[],'R':[]};rest=None;anchors=[]
    for k in range(count):
        for side in data:
            left=side=='L';u=smooth(k,374,555)
            if left:
                s=3.45+(k-48)*1.30/60
                eye=blend(near,[-17.,-2.48,15.2],smooth(k,0,85))
                V=np.r_[s*C,eye];eta=0.
                mean=norm(sum(apparent(V,m['center'],0) for m in main))
                direction=norm(blend(base['camera']['forward'],mean,smooth(k,0,78)))
                fov=67
            else:
                # Both apparent contact and the changing sky remain in shot.
                land=smooth(k,335,550)
                s=1.25+(k-115)*.72/60+land
                eye=np.array([-13.9,-1.80,11.8])
                V=world(s,eye);eta=origin(s)[2]
                look=np.array([-5.6,1.0,.0])
                direction=apparent(V,look,eta)
                pitch=np.arcsin(direction[1])+np.radians(11)*smooth(k,240,520)+np.radians(2)*land
                horizontal=norm(np.array([direction[0],0,direction[2]]))
                direction=horizontal*np.cos(pitch)+np.array([0,np.sin(pitch),0])
                fov=103+10*u+2*land
            cam=camera(V[1:],direction,eta,V[0],s)
            sec=[];objs=[];hist=[]
            for j,m in enumerate(base['mouths'][2:]):
                new=dict(m,unitC=C)
                if not left:
                    h=histories['ring'+str(j)];ret=h.retarded(V);X,U,E,proper=h.pose(ret)
                    vel=U[1:]/U[0]
                    B=np.array([boost(e,-vel)[1:] for e in E])
                    new.update(center=(X[1:]-X[0]*vel).tolist(),velocity=vel.tolist(),
                               basis=(np.array(m['basis'])@B).tolist(),clock=proper*C-X[0]/U[0])
                sec.append(new)
            for obj in base['objects']:
                key=obj['id'];o=dict(obj)
                o.pop('loopPair',None)
                if left:
                    # Initial circulating clock was authored at 0.8 m/s when c was 1 m/s.
                    o['velocity']=[0,0,.8/C if key=='loopClock' else 0]
                elif key in fixed_ids:
                    o['style']=17
                else:
                    h=histories[key];ret=h.retarded(V)
                    # Finite inertia segments cover a whole direct-light crossing of the material.
                    radius=np.linalg.norm(o['size'])
                    width=max(.5,radius/C*2.2)
                    edge=np.linspace(ret-width,ret+width,7)
                    chunks=[]
                    for j,ss in enumerate((edge[:-1]+edge[1:])/2):
                        X,U,E,proper=h.pose(ss)
                        chunks.append(dict(O=X.tolist(),U=U.tolist(),E=E.tolist(),clock=proper*C,
                            lo=None if j==0 else float(np.interp(edge[j],grid,h.X[:,0])),
                            hi=None if j==5 else float(np.interp(edge[j+1],grid,h.X[:,0]))))
                    hist.append([key,chunks])
                objs.append(o)
            if not left:
                ray=apparent(V,main[0]['center'],eta)
                ax=norm(np.cross(direction,[0,1,0]));ay=np.cross(ax,direction)
                focal=960/np.tan(np.radians(fov/2))
                anchors.append([float(960+focal*(ray@ax)/(ray@direction)),float(540-focal*(ray@ay)/(ray@direction))])
            data[side].append(dict(params=params,settings=dict(base['settings'],lightSpeed=C,doppler=True,colorShift=True,fov=fov),
                              mouths=main+sec,camera=cam,objects=objs,history=hist,side=side))
            if not left and k==620:
                rest=dict(params=params,settings=data[side][-1]['settings'],camera=camera(eye,direction,0.,0.,0.),objects=[],mouths=[])
                for j,m in enumerate(base['mouths']):
                    fresh=dict(m,unitC=C)
                    if j>=2:
                        h=histories['ring'+str(j-2)];i=round((s-grid[0])*80)
                        fresh.update(center=h.pos[i].tolist(),basis=Rotation.from_quat(h.quat[i]).apply(m['basis']).tolist())
                    rest['mouths'].append(fresh)
                for o in base['objects']:
                    fresh=dict(o,velocity=[0,0,0]);fresh.pop('loopPair',None)
                    if o['id'] in histories:
                        h=histories[o['id']];i=round((s-grid[0])*80)
                        fresh.update(position=h.pos[i].tolist(),angles=basis_angles(Rotation.from_quat(h.quat[i]).as_matrix().T))
                    rest['objects'].append(fresh)
                rest['rindlerShot']=dict(c=C,referenceAcceleration=G,referenceMouth=0,properDistance=H,
                        lowerProperTime=s,upperProperTime=s+(H/C)*eta,accelerationOnsetSeconds=rise)
    (w/'anchors.json').write_text(json.dumps(anchors),'utf8')
    (w/'states.json').write_text(json.dumps(data,separators=(',',':'),ensure_ascii=False),'utf8')
    (w/'rest.scene.json').write_text(json.dumps(rest,indent=2,ensure_ascii=False),'utf8')
    print('ground hyperbola ct0, horizon:',ct_origin,horizon)
    print('final acceleration and lapse:',25/33,33/25)


if __name__=='__main__':build()


