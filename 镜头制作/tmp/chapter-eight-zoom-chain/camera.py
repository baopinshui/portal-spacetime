from pathlib import Path
import json,sys,math,time,numpy as np
p=Path(__file__).resolve().parent
root=p.parents[1]
prior=p.parent/'chapter-eight-future'
scene=json.loads((prior/'next.json').read_text('utf8'))
cam=scene['camera']
C=scene['settings']['lightSpeed']
first=139972;end=140210;n=end-first
delta=first-138964
def frame(k,fov):
    t=(delta+k)*C/60
    return dict(camera={**cam,'coordinateTime':cam['coordinateTime']+t,'properTime':cam['properTime']+t},fov=fov)
# Advance observation time continuously after the held explanatory inset.
# Match the main sequence and normal rate again before the B start cue.
def ramp(t,d):
    if t<=0:return 0.
    if t>=d:return t-.5*d
    u=t/d
    return d*u**4*(2.5+u*(-3+u))
def travel(t):
    a,b=57.,147.
    u=(ramp(t,a)-ramp(t-b,a))/b
    return u
def state(k):
    normal=ramp(k,54)
    u=travel(k)
    timeoff=normal+(delta+27)*u
    # Compensate perspective loss of the nearest image as its retarded
    # position recedes. Only the angular field changes, never the basis.
    zoom=math.tan(math.pi/6)/math.tan(math.radians(6.12/2))
    visual=travel(k*204/190)
    distance=9.08
    compensation=1+timeoff*(5.38/5.4)/(60*distance)
    endfactor=1+(delta+n-1)*(5.38/5.4)/(60*distance)
    lens=compensation*(1+(zoom/endfactor-1)*visual)
    return frame(timeoff-delta,math.degrees(2*math.atan(math.tan(math.pi/6)/lens)))
def trajectory():
    take=[state(i) for i in range(n)]
    for i in range(n):
        assert {k:v for k,v in take[i]['camera'].items() if k not in ('coordinateTime','properTime')}=={k:v for k,v in cam.items() if k not in ('coordinateTime','properTime')}
    assert math.isclose(take[0]['camera']['coordinateTime'],cam['coordinateTime'])
    assert math.isclose(state(n)['camera']['coordinateTime']/C,74+32/60)
    assert all(a['fov']>=b['fov'] for a,b in zip(take,take[1:]))
    (p/'next.json').write_text(json.dumps({**scene,'camera':take[-1]['camera'],'settings':{**scene['settings'],'fov':take[-1]['fov']}},ensure_ascii=False,indent=1),'utf8')
    return take
def write(job,data,w,ss=1,selected=None):
    path=p/'job.json'
    assert not path.exists() and not (p/(job+'.job')).exists()
    (p/'take.json').write_text(json.dumps(data),'utf8')
    spec=dict(id=job,frames=list(range(len(data))) if selected is None else selected,w=w,ss=ss)
    (p/'pending.json').write_text(json.dumps(spec),'utf8')
    (p/'pending.json').rename(path)
    print(job,len(spec['frames']),w,ss)
if __name__=='__main__' and sys.argv[1]=='scout':
    vals=[(-delta,60),(0,60),(237,60),(0,32),(82,22),(144,15),(182,11),(218,8),(237,6),(237,4),(237,3),(237,2),(237,1),(237,.6)]
    write('scout',[frame(k,f) for k,f in vals],864)
    print('times',frame(0,60)['camera']['coordinateTime']/C,frame(n,60)['camera']['coordinateTime']/C)
