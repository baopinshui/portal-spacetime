from pathlib import Path
import json,sys,re,shutil
from course import *
def prep(mode):
    path=w/mode;path.mkdir(exist_ok=True)
    parent=(w/'scene.html').read_text('utf8');anchor='window.beginCompound=async function(width){'
    i=parent.rindex(anchor);j=parent.index('})();\nsyncParameters();syncCameraUI();initialize();',i)
    shot=parent[i:j]
    key='const {cfg,route,aim}=';i=shot.index(key)+len(key);obj,n=json.JSONDecoder().raw_decode(shot[i:])
    cfg=obj['cfg'];t,vel,states,Q=course(-1,.0095,40)
    for idx,m in enumerate(cfg['mouths']):
        src=last['mouths'][idx]
        m.update(center=src['center'],basis=[f[1:] for f in src['frame'][1:]],velocity=[0,0,0],clock=src['tau']-T)
        if idx:
            del m['motion'];continue
        def keyframe(t,v):return dict(tau=float(t),a=[0,0,0],omega=[0,float(v),0])
        if mode.startswith('uniform'):
            e,ang=states[-1,:2];angle=ang-np.pi
            m.update(basis=[[np.sin(angle),0,np.cos(angle)],[0,1,0],[-np.cos(angle),0,np.sin(angle)]])
            m['motion']=dict(mode='loop',reference=float(e),keys=[keyframe(e,1.16),keyframe(e+2*np.pi/1.16,1.16)])
        else:
            m['motion']=dict(mode='once',reference=tau,keys=[keyframe(750,0),keyframe(757,.156)]+[keyframe(a,b) for a,b in zip(t,vel)]+[keyframe(859,1.16),keyframe(865,0)])
            # At the previous-shot reference event the new acceleration may already be visible on nearby rays.
            # Anchor instead immediately before its first key with the known unaccelerated orientation there.
            e=t[0];ang=angle0+.156*(e-tau)
            m.update(basis=[[np.sin(ang),0,np.cos(ang)],[0,1,0],[-np.cos(ang),0,np.sin(ang)]])
            m['motion']['reference']=e
    if mode=='general':
        # A future center acceleration cannot physically change the earlier arriving photons.
        # Its only role in this control is to select the general trajectory representation.
        keys=cfg['mouths'][0]['motion']['keys']
        keys += [dict(tau=a,omega=[0,0,0],a=[0,v,0]) for a,v in [(867,.012),(869,0),(871,-.012),(873,0)]]
    shot=shot[:i]+json.dumps(obj,ensure_ascii=False)+shot[i+n:]
    shot=shot.replace('tr=>separated(tr,o,g.R+g.a)','tr=>!tr.active||separated(tr,o,g.R+g.a)').replace('t=>t.samples.length','t=>t.samples?.length||0')
    html=(root/'portal_realtime_v3_3.html').read_text('utf-8-sig')
    entry='syncParameters();syncCameraUI();initialize();'
    (path/'scene.html').write_text(html.replace(entry,'(()=>{'+shot+'})();\n'+entry),'utf8');shutil.copyfile(w/'render.cjs',path/'render.cjs')
if __name__=='__main__':
    for mode in sys.argv[1:]:prep(mode)

