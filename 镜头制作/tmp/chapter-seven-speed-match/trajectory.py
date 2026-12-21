from pathlib import Path
import json
import os
import shutil
import sys

import numpy as np
from scipy.interpolate import CubicHermiteSpline, CubicSpline, PchipInterpolator

w=Path(__file__).resolve().parent
previous=w.parent/'chapter-seven-impact-timing'
sys.path.insert(0,str(previous))
import build as prior
from plan import curve, ease, loc, local

boundaries=[107400,107826,107910,107957,108060,108297]
names=['第六节_回望双门至俯冲中途','第七节_俯冲接近断面','第七节_切入与升格','第七节_断面标题近景','第七节_飞远后回望门面']
T0=boundaries[1]
release=-218

def make_arrival():
    # Evaluate the original camera in its continuous source parameter. Sampling
    # the pre-flight orbit is only needed between its original 60-Hz poses.
    orbit=prior.scene['poses']
    raw={}
    for key in ('q','aim'):
        vals=np.array([p[key] for p in orbit])
        raw[key]=CubicSpline(np.arange(len(vals))-426,vals,axis=0)
    original=json.loads((previous/'poses.json').read_text('utf8'))
    qend=np.array([1.2,.04,.84]);aend=np.array([2.02,0,.675])
    forward=prior.gel.unit(aend-qend)
    velocity=np.array([-.19,0,2.96])/60
    moving=.18/(prior.source_end-prior.front)
    def final_pose(s):
        shift=(s-prior.source_end)*velocity
        return qend+shift+(s-prior.source_end)*moving*forward,aend+shift
    keys=[-75,-43,-12,22,56,78,92,98,105]
    curves=[]
    for key,dv in [('q',velocity+moving*forward),('aim',velocity)]:
        points=[loc(original[426+r][key]) for r in keys[:-1]]
        points.append(final_pose(105)[0 if key=='q' else 1])
        init=(loc(orbit[352][key])-loc(orbit[350][key]))/2
        curves.append(curve(keys,points,init,dv))
    fov=PchipInterpolator([-426,-75,-12,56,78,92,98,105],[89,89,86,79,72,63,57,53])
    def arrive(s):
        if s<-75:
            return raw['q'](s),raw['aim'](s),float(fov(s))
        eye,at=final_pose(s) if s>=105 else (curves[0](s),curves[1](s))
        return local(eye),local(at),float(fov(min(105,s)))
    ss=np.linspace(-75,105,18001)
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(curves[0](ss),axis=0),axis=1))]
    midpoint=float(np.interp(arc[-1]*.5,arc,ss))
    return arrive,midpoint

arrive,midpoint=make_arrival()

def ramp_integral(x):
    return 2.5*x**4-3*x**5+x**6

def early_camera(r):
    # Land halfway along the original spatial path on the narration seam, then
    # recover the exact source frame and velocity before the editor's slow cut.
    b=(84-midpoint-6)/78
    if r>=84:return r
    if r>=72:
        return midpoint+b*r+(1-b)*12*ramp_integral((r-72)/12)
    if r>=0:return midpoint+b*r
    start=midpoint-64*(1+b)
    if r>=-128:
        return start+(r+128)+(b-1)*128*ramp_integral((r+128)/128)
    return r+(start+128)*ease((r+286)/96)

def hand_speed(r):
    # PR reports track in/out in the rate-scaled clock. These lines recover
    # the actual source frames, including its 0.247-frame overlap at the cut.
    fn=[lambda f:f, lambda f:84+.601*(f-84),lambda f:112+(205/103)*(f-131)]
    rates=[1.,.601,205/103]
    for j,cut in enumerate([84,131]):
        width=3
        if cut-width<=r<=cut+width:
            a,b=cut-width,cut+width
            return float(CubicHermiteSpline([a,b],[fn[j](a),fn[j+1](b)],[rates[j],rates[j+1]])(r))
    return fn[0 if r<84 else 1 if r<131 else 2](r)

def departure(j):
    # The downstream shot is the original camera trajectory at 150%.
    t=float(exit_time(j));eye=exit_eye(j)
    delta=np.array([2.02-.19*(t-.493),0,.675+2.96*(t-.493)])-eye
    angle=np.arctan2(delta[0],delta[2]);tilt=np.arctan2(delta[1],np.hypot(delta[0],delta[2]))
    back=np.array([0,.03,0])-eye
    u=ease((j-159)/149)
    angle=(1-u)*angle+u*(np.arctan2(back[0],back[2])+2*np.pi)
    tilt=(1-u)*tilt+u*np.arctan2(back[1],np.hypot(back[0],back[2]))
    direction=np.array([np.sin(angle)*np.cos(tilt),np.sin(tilt),np.cos(tilt)*np.cos(angle)])
    q=local(eye)
    return q,q+direction@prior.axis,t,float(53+20*ease(j/126)+3*ease((j-166)/131)),float(1-ease((j-16)/100))

exit_eye=curve([0,50,112,173,245,320,355],[[1.2,.04,.84],[.66,.25,1.1],[.42,.48,1.63],[.32,.66,2.28],[.45,.74,3.75],[.53,.64,4.7],[.55,.61,4.86]],np.zeros(3),np.zeros(3))
exit_time=curve([0,18,50,107,160,220,280,355],[.493,.511,.72,1.4,2.12,3.,3.99,4.98],0,None)

def build():
    frames=[]
    for f in range(boundaries[0],boundaries[-1]):
        r=f-T0
        if r<234:
            src=hand_speed(r)
            tphase=prior.phase(src)
            camera=prior.phase(early_camera(src))
            eye,at,zoom=arrive(camera)
            t=(tphase-78)/60
            ink=float(ease((tphase-89)/15))
        else:
            eye,at,t,zoom,ink=departure((r-234)*1.5)
        frames.append(dict(q=eye.tolist(),aim=at.tolist(),t=t,up=[0,1,0],fov=zoom,ink=ink))
    (w/'poses.json').write_text(json.dumps(frames,separators=(',',':')),'utf8')
    manifest=json.loads((previous/'first.json').read_text('utf8'))
    all_packets=json.loads((prior.prev/'manifest.json').read_text('utf8'))
    pre=[p for p in manifest['packets'] if p['start']<0]
    all_packets.update(start=pre[0]['start'],worldBounds=manifest['worldBounds'],
                       packets=pre+all_packets['packets'],samples=[p['start'] for p in pre]+all_packets['samples'])
    all_packets['bytes']=sum(p['bytes'] for p in all_packets['packets'])
    mesh=w/'mesh-title';mesh.mkdir(exist_ok=True)
    for p in all_packets['packets']:
        source=(previous if p['start']<0 else prior.prev)/'mesh-title'/p['file']
        if not (mesh/source.name).exists():os.link(source,mesh/source.name)
    (w/'first.json').write_text(json.dumps(all_packets,ensure_ascii=False),'utf8')
    for name in ['ink.png','shot.html']:shutil.copyfile(previous/name,w/name)
    (w/'render.cjs').write_text((previous/'render.cjs').read_text('utf8').replace('18717','18718'),'utf8')
    bg=w/'half';bg.mkdir(exist_ok=True)
    for k in range(141):
        p=bg/f'f{k:04}.png'
        if not p.exists():os.link(previous/'orbit'/p.name,p)
    print('midpoint',midpoint,'release',T0+release,'departure',(T0+234))

if __name__=='__main__':build()
