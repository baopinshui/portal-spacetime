from pathlib import Path
import json,math
import numpy as np
w=Path(__file__).resolve().parent;prev=w.parent/'chapter-six-horizon-flight'
start,soft,clear,end=105145,105316,105685,106028
old=json.loads((prev/'route.json').read_text('utf8'))['rows']
s=old[-1];T0=s['T'];U=np.array(s['U']);boost=U[1:];v=boost/U[0];q0=np.array(s['state']['q'])
preDt=T0-old[-2]['T'];dt=.019
cfg=json.loads((prev/'configuration.json').read_text('utf8'))
A,B=[np.array(m['center']) for m in cfg['mouths']];normal=np.array(cfg['mouths'][1]['basis'][2]);endQ=B-6.8*normal+[0,.82,0];endAim=B+[0,.46,0]
cfg['mouths'][0]['motion']['keys'][-2]['tau']=953
cfg['mouths'][0]['motion']['keys'][-1]['tau']=960
def ease(u):
    x=np.clip(u,0,1);return x**3*(10-15*x+6*x*x)
def deriv(u):return 30*u*u*(1-u)**2
def area(u):
    x=np.clip(u,0,1);return x**4*(2.5-3*x+x*x)+max(u-1,0)
def advance(n):return preDt*n+(dt-preDt)*92*area(n/92)
begin=soft-start+40;finish=clear-start-45;N=finish-begin;travel=40
q1=q0+v*advance(begin+1);T1=T0+advance(begin+1)
carry=v*dt*N;delta=endQ-q1-carry*.5
lift=np.array([-.9,3.8,0])
def unit(x):return x/np.linalg.norm(x)
E0=np.array(s['E']);initial=E0[:,1:]-np.outer(E0[:,0],boost)/(U[0]+1)
def pose(k):
    n=k+1
    if k<begin:
        t=advance(n);q=q0+v*t;T=T0+t;vel=v.copy();u=0
    elif k<finish:
        u=(k-begin)/N;e=ease(u);ed=deriv(u)
        q=q1+carry*(u-area(u))+delta*e+lift*(64*u**3*(1-u)**3)
        vu=carry*(1-e)+delta*ed+lift*(192*u*u*(1-u)**2*(1-2*u))
        T=T1+dt*N*u+(travel-dt*N)*e
        vel=vu/(dt*N+(travel-dt*N)*ed)
    else:
        q=endQ;T=T1+travel+dt*(k-finish);vel=np.zeros(3);u=1.
    gamma=1/np.sqrt(1-np.dot(vel,vel));b=vel*gamma
    aim=A+(endAim-A)*ease(u)
    line=unit(aim-q)
    direction=unit(line+b*(1+np.dot(b,line)/(gamma+1)))
    # Parallel transport the previous screen horizontal by the smallest rotation to the new sightline.
    forward=initial[2];axis=np.cross(forward,direction)
    def rotate(vec):return vec+np.cross(axis,vec)+np.cross(axis,np.cross(axis,vec))/(1+np.dot(forward,direction))
    r=unit(rotate(initial[0]));upr=unit(np.cross(r,direction))
    level=unit(np.cross(direction,[0,1,0]));ang=np.arctan2(np.dot(level,upr),np.dot(level,r))*ease(u)
    right=unit(r*np.cos(ang)+upr*np.sin(ang))
    rest=np.array([right,unit(np.cross(right,direction)),direction])
    E=np.column_stack((rest@b,rest+np.outer(rest@b,b)/(gamma+1)))
    return dict(T=float(T),q=q.tolist(),U=[float(gamma),*b.tolist()],E=E.tolist())
rows=[pose(k) for k in range(-1,end-start)]
assert np.linalg.norm(np.array(rows[0]['E'])-s['E'])<1e-11
assert all(math.isfinite(row['U'][0]) and row['U'][0]<1.5 for row in rows)
assert np.linalg.norm(np.array(rows[-1]['q'])-endQ)<1e-12
assert rows[-1]['T']<950
clearance=[]
for row in rows:
    q=np.array(row['q'])
    for o in cfg['objects']:
        gap=q-np.array(o['position'])
        if o['type'] in ('box','clock'):distance=np.linalg.norm(np.maximum(np.abs(gap)-o['size'],0))
        elif o['type']=='sphere':distance=np.linalg.norm(gap)-o['size'][0]
        else:continue
        clearance.append(distance)
assert min(clearance)>.4,min(clearance)
data=dict(rows=rows,clearance=min(clearance),move=[begin,finish],cut=[soft-start,clear-start])
(w/'route.json').write_text(json.dumps(data,separators=(',',':')),'utf8')
s=(prev/'scene.html').read_text('utf8');i=s.rindex('const {cfg,route,aim}=')+len('const {cfg,route,aim}=');a,z=json.JSONDecoder().raw_decode(s[i:]);a['cfg']=cfg;s=s[:i]+json.dumps(a,ensure_ascii=False)+s[i+z:]
i=s.rindex('  const data=');j=s.index('};\n})();\nsyncParameters();',i)
shot="""  const rows=/* ROWS */;
  window.compoundFrame=k=>{
    const r=rows[k+1];camera.state={chart:0,pair:0,q:r.q};camera.U=r.U.slice();camera.E=r.E.map(e=>e.slice());
    camera.mode='free';camera.coordinateTime=r.T;settings.fov=360*Math.atan(960/1054)/Math.PI;
    draw(view,true);ctx.drawImage(canvas,0,0);
    return film.toDataURL('image/jpeg',.977).split(',')[1];
  };
  return {last:rows.at(-1),renderer:getState().render.renderer};
"""
(w/'scene.html').write_text(s[:i]+shot.replace('/* ROWS */',json.dumps(rows,separators=(',',':')))+s[j:],'utf8')
(w/'render.cjs').write_text((prev/'render.cjs').read_text('utf8').replace('range(0,702)','range(0,883)'),'utf8')
print('min clearance, endpoint time',min(clearance),rows[-1]['T'])
