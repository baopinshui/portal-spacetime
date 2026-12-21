from model import *
from tidal import tidal
from scipy.interpolate import PchipInterpolator
from scipy.integrate import quad
from functools import lru_cache
base=w.parent/'chapter-six-horizon-blur';old=json.loads((base/'full/scene.json').read_text('utf8'))['last']
cfg=json.JSONDecoder().raw_decode((w.parent/'chapter-six-rim-speed/uniform/scene.html').read_text('utf8').rsplit('const {cfg,route,aim}=',1)[1])[0]['cfg']
N=1372;endk=1317;T0=old['T'];q0=np.array(old['q']);A,B=[np.array(z['center']) for z in cfg['mouths']]
X,Y,Z=np.array(cfg['mouths'][1]['basis']);y0=.82;v=.65;x0=1.42
def unit(x):return x/np.linalg.norm(x)
d=unit(6.5*Z-x0*X);length=hypot(6.5,x0);ramp=3.2
entry=length/v+ramp*.5
def ease(x):
    a=np.clip(x,0,1);return a**3*(10+a*(-15+6*a))
def area(x):
    a=np.clip(x,0,1);return a**4*(2.5-3*a+a*a)+max(x-1,0)
def kin(t):
    u=np.clip(t/9,0,1)
    q=q0+d*(v*ramp*area(t/ramp))-y0*ease(u)*Y
    vel=d*(v*ease(t/ramp))-Y*(y0/9*30*u*u*(1-u)**2)
    return q,vel
taufn=lambda t:sqrt(1-kin(t)[1]@kin(t)[1]);tauEntry=quad(taufn,0,entry,points=[ramp,9])[0]
ps=go(x0,tmax=25,v=v,tan=x0/6.5)
star=ps[-1][1].y[4,-1];tauStar=tauEntry+star
def get(t):
    c,p=ps[0] if t<ps[0][1].t[-1] else ps[1]
    return c,p.sol(t)
def event(t):
    c,z=get(t);x,s,phi,lg,tau,angle=z
    ng=math.cos(phi),math.sin(phi);m=-ng[1],ng[0]
    def embed(z):return np.array([z[0],0,z[1]]) if c==2 else np.array([z[1],z[0],0])
    dn=embed(ng);mn=embed(m);ey=np.array([0,1,0]) if c==2 else np.array([0,0,1])
    G=exp(lg);P=sqrt(-math.expm1(-2*lg))*G
    q=[x,0.,s] if c==2 else [s,x,0.]
    rest=np.array([-sin(angle)*dn+cos(angle)*mn,ey,cos(angle)*dn+sin(angle)*mn])
    return c,q,P*dn,rest,lg,tau
# Timing knots in physical coordinate seconds measured from departure; the final logarithmic
# branch advances to infinity while its corresponding remaining proper time shrinks to zero.
keys=[-1,75,178,280,345,392,420,500,600,690,800,900,1000,1069,1120,1180,1225,1255,1285]
values=[0,2.2,6.4,10.1,entry-.66,entry-.13,entry,entry+.24,entry+.48,entry+.68,entry+.89,entry+1.05,entry+1.19,entry+1.32,entry+1.50,entry+1.74,entry+2.05,entry+2.48,entry+3.10]
clock=PchipInterpolator(keys,values);slope=clock.derivative()(keys[-1]);C=slope*(endk-keys[-1])
def physical(k):
    if k<=keys[-1]:return float(clock(k))
    u=(k-keys[-1])/(endk-k)
    return values[-1]+C*u+.70*u*u
limitZ=ps[-1][1].sol(21.);kappa=rhs(3,21.,limitZ)[3]
limitCoef=tidal(3,*limitZ[:3],limitZ[3])
def frame(k):
    terminal=k>=endk
    if terminal:return dict(terminal=True,tau=float(tauStar),dt=None)
    dt=physical(k);t=dt-entry
    if t>=16:
        z=get(16)[1];lg=z[3]+kappa*(t-16)
        return dict(terminal=False,blank=True,dt=dt,tau=float(tauStar),logRem=(-lg-math.log(kappa))/math.log(10),logT=(2*lg+math.log(limitCoef))/math.log(10))
    if t<0:
        q,vel=kin(dt);G=1/sqrt(1-vel@vel);u=G*vel
        aim=unit(q0+length*d-y0*Y-q)
        sight=unit(aim+u*(1+np.dot(u,aim)/(1+G)))
        e=ease(dt/3.2);f=unit((1-e)*np.array(old['E'][-1][1:])+e*sight)
        r=unit(np.cross(f,Y));up=unit(np.cross(r,f));rest=np.array([r,up,f]);c=0;T=T0+dt
        tau=quad(taufn,0.,dt,points=[i for i in [ramp,9] if 0<i<dt],epsabs=1e-10)[0]
        logT=None;rem=tauStar-tau
    else:
        c,q,u,rest,lg,localTau=event(t);tau=tauEntry+localTau;G=exp(lg);T=T0+dt+cfg['mouths'][1]['clock']
        _,z=get(t);coef=tidal(c,*z[:3],lg);logT=(math.log(coef)+2*lg)/math.log(10) if coef>0 else None
        if t>2.0:
            # Integrate the positive tail, avoiding subtraction of almost equal proper times.
            rem=quad(lambda v:exp(-get(v)[1][3]+lg),t,25,epsabs=1e-10,points=[x for x in [ps[0][1].t[-1]] if t<x<25])[0]*exp(-lg)
        else:rem=star-localTau
    E=np.column_stack([rest@u,rest+np.outer(rest@u,u)/(1+G)])
    return dict(terminal=False,blank=bool(t>6),dt=dt,tau=float(tau),logRem=math.log10(rem),q=list(q),T=float(T),c=c,U=[float(G),*u.tolist()],E=E.tolist(),rest=rest.tolist(),logT=logT)
def build():
    rows=[frame(k) for k in range(-1,N)]
    route=dict(rows=rows,tauStar=float(tauStar),entry=float(entry),tauEntry=tauEntry,endk=endk)
    (w/'route.json').write_text(json.dumps(route,separators=(',',':'),allow_nan=False),'utf8')
    p=(base/'scene.html').read_text('utf8');key='const {cfg,route,aim}=';i=p.rindex(key)+len(key);d,n=json.JSONDecoder().raw_decode(p[i:]);d['cfg']=cfg;p=p[:i]+json.dumps(d,ensure_ascii=False)+p[i+n:]
    i=p.rindex('  const rows=');j=p.index('};\n})();\nsyncParameters();',i)
    shot=(w/'shot.js').read_text('utf-8-sig').replace('/* ROUTE */',json.dumps(route,separators=(',',':')))
    (w/'scene.html').write_text(p[:i]+shot+p[j:],'utf8')
    (w/'render.cjs').write_text((base/'render.cjs').read_text('utf8').replace('range(0,883)','range(0,1372)'),'utf8')
    print(tauEntry,tauStar,ps[0][1].t[-1],rows[endk]['dt'],rows[endk]['logT'])
if __name__=='__main__':build()

