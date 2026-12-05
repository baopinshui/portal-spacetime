from pathlib import Path
import json,math,os,re,sys
import numpy as np

w=Path(__file__).resolve().parent
c=Path(os.environ['TEMP'])/'portal-ch6-light-approach'
c.mkdir(exist_ok=True)
prior=c.parent/'portal-ch6-matched-return'
base=w.parent/'chapter-six-axis-flight'
count=886
def unit(v):return v/np.linalg.norm(v)
def ease(k,a,b):
    u=np.clip((k-a)/(b-a),0,1)
    return u**3*(10+u*(-15+6*u))
def integral(k,a,b):
    u=np.clip((k-a)/(b-a),0,1)
    return (b-a)*u**4*(2.5-3*u+u*u)+max(k-b,0)
def motion():
    prev=json.loads((prior/'route.json').read_text())['frames'][-1]
    cfg=json.loads((w.parents[1]/'剪辑/分镜/第六节_A门动端反射/A门棋盘球反射.json').read_text('utf8'))
    start=prev['T'];omega=.31;phase0=prev['phi'];ramp=2.;target=cfg['camera']
    phiGoal=omega*target['coordinateTime']%(2*math.pi)
    travel=(phiGoal-phase0+(.31-.16)*ramp/2)/omega
    speed=1.263378614;slow=.055;land=720
    mid=(travel*60-slow*land)/(speed-slow);lo,hi=mid-113,mid+113
    m=cfg['mouths'][0];m['motion']={'mode':'loop','reference':start,'keys':[
        {'tau':start+t,'a':[0,0,0],'omega':[0,v,0]} for t,v in [(-16,.16),(0,.16),(2,.31),(18,.31),(22,.16)]]}
    co,si=math.cos(phase0),math.sin(phase0)
    m['basis']=[[co,0,-si],[0,1,0],[si,0,co]]
    p0=np.array(prev['state']['q']);goal=np.array(target['state']['q'])
    velocity=np.array(prev['U'][1:])/prev['U'][0]
    p1=p0+velocity*speed/60*735/(3*1.6)
    p2=goal+np.array([-.70,.08,.97])
    frame=np.array(prev['E'])
    rest=frame[:,1:]-np.outer(frame[:,0],np.array(prev['U'][1:]))/(1+prev['U'][0])
    aim=np.array(target['E'][2][1:]);frames=[]
    for k in range(count):
        dt=(speed*k-(speed-slow)*integral(k,lo,hi))/60
        phi=phase0+.16*dt+.15*integral(dt,0,ramp)
        u=1-(1-min(k/735,1))**1.6
        eye=(1-u)**3*p0+3*u*(1-u)**2*p1+3*u*u*(1-u)*p2+u**3*goal
        f=unit((1-ease(k,0,540))*rest[2]+ease(k,0,540)*aim)
        vel=velocity*(1-ease(k,0,55))
        a=.30-.26*ease(k,35,170)
        local=eye-np.array(m['center'])
        lx=local[0]*math.cos(phi)-local[2]*math.sin(phi)
        lz=local[0]*math.sin(phi)+local[2]*math.cos(phi)
        gap=math.hypot(max(0,math.hypot(lx,local[1])-2),lz)-a
        frames.append(dict(T=start+dt,phi=phi,eye=eye.tolist(),f=f.tolist(),velocity=vel.tolist(),
                           fov=96-34*ease(k,88,655),a=a,gap=gap))
    assert min(p['gap'] for p in frames)>0, min((p['gap'],i) for i,p in enumerate(frames))
    assert abs(frames[land]['phi']-phiGoal)<1e-9
    del cfg['camera']
    route={'frames':frames,'cfg':cfg,'target':target,'timeOffset':start+travel-target['coordinateTime']}
    (c/'route.json').write_text(json.dumps(route,separators=(',',':')),'utf8')
    print('clock, minimum outside clearance',start,frames[-1]['T'],min(p['gap'] for p in frames))
    return route
def build():
    route=motion();source=(base/'scene.html').read_text('utf8')
    i=source.index('(()=>{window.beginWait=')
    j=source.index('syncParameters();syncCameraUI();initialize();',i)
    main=(w/'left.js').read_text('utf8').replace('ROUTE_DATA',json.dumps(route,separators=(',',':')))
    (c/'scene.html').write_text(source[:i]+'(()=>{'+main+'})();\n'+source[j:],'utf8')
    runner=(base/'render.cjs').read_text('utf8').replace("process.argv.includes('--half')?960:1920",'960').replace('range(0,1396)',f'range(0,{count})')
    (c/'left.cjs').write_text(runner,'utf8')
    old=w.parent/'chapter-six-embedded-return'
    install=(old/'append.jsx').read_text('utf-8-sig').replace(old.name,w.name)
    install=install.replace('第六节_蓝门出口的问号_白字描边.mp4','第六节_门内折返并从A门弹出_恒速折返.mp4').replace('a===83658&&b===83923','a===84348&&b===84593').replace('a<84593&&b>83923','a<85479&&b>84593')
    cuts=[[84593,84806,'第六节_静态观者转向光学机位.mp4'],[84806,85175,'第六节_掠入动门的光.mp4'],[85175,85479,'第六节_棋盘球和门面反射像.mp4']]
    (w/'cuts.json').write_text(json.dumps(cuts,ensure_ascii=False),'utf8')
    (w/'install.jsx').write_text(re.sub(r'var edits=\[.*?\];','var edits='+json.dumps(cuts,ensure_ascii=False)+';',install),'utf-8-sig')
    live=(old/'live.jsx').read_text('utf-8-sig').replace(old.name,w.name).replace('85000','85700')
    (w/'live.jsx').write_text(live,'utf-8-sig')
if __name__=='__main__':build()
