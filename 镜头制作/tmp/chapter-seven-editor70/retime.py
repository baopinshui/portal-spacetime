from pathlib import Path
import json, os, shutil, sys
w=Path(__file__).resolve().parent;source=w.parent/'chapter-seven-pyramid-debris';native=source.parent/'chapter-seven-manual-cue';sys.path.insert(0,str(native));import manual
path=manual.path;original=json.loads((native/'poses.json').read_text())
N=67;source_len=47;wing=2.;middle=(source_len-wing)/(N-wing)
def src(k):
    if k>=N-wing:return source_len-src(N-k)
    if k>=wing:return .5*wing*(1+middle)+(k-wing)*middle
    x=k/wing;return k+(middle-1)*wing*(x**3-.5*x**4)
def pose(k):
    s=path.prior.phase(path.hand_speed(84+src(k)));eye,aim,fov=path.arrive(s)
    return dict(q=eye.tolist(),aim=aim.tolist(),t=(s-78)/60,fov=fov,up=[0,1,0],ink=float(path.ease((s-89)/15)))
assert abs(src(0))<1e-12 and abs(src(N)-47)<1e-12
for j,i in [(0,797),(N,844)]:
    p=pose(j);assert all(abs(a-b)<1.e-9 for a,b in zip(p['q'],original[i]['q']));assert abs(p['t']-original[i]['t'])<1.e-9
poses=[pose(k) for k in range(N)];assert all(a['t']<b['t'] for a,b in zip(poses,poses[1:]));(w/'poses.json').write_text(json.dumps(poses),'utf8');(w/'source-frames.json').write_text(json.dumps([src(k) for k in range(N+1)]),'utf8')
mesh=w/'mesh-title';mesh.mkdir(exist_ok=True)
for packet in (source/'mesh-title').glob('*.gz'):
    dest=mesh/packet.name
    if not dest.exists():os.link(packet,dest)
for name in ('first.json','ink.png','shot.html'):shutil.copyfile(source/name,w/name)
(w/'render.cjs').write_text((source/'render.cjs').read_text().replace('18722','18723'),'utf8')
