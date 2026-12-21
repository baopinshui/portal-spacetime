"""Camera and FEM use the same source clock throughout the approach."""
import gzip
import hashlib
import json
import os
import shutil
import struct
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator

w = Path(__file__).resolve().parent
prev = w.parent / 'chapter-seven-material-flight'
sys.path.insert(0, str(prev))
from plan import axis, curve, ease, gel, loc, local, scene

start, finish, front = 98, 316, 105
ramp = 14
source_end = 78 + 60 * .493
slow = (source_end - start - ramp/2) / (finish - start - ramp/2)

def phase(frame):
    if frame < start:
        return frame
    d = frame - start
    x = min(1., d / ramp)
    integrated = ramp * (x - 2.5*x**4 + 3*x**5 - x**6)
    return start + slow*d + (1-slow)*integrated

def make_poses():
    eye_end = np.array([1.2, .04, .84])
    aim_end = np.array([2.02, 0, .675])
    forward = gel.unit(aim_end - eye_end)
    velocity = np.array([-.19, 0, 2.96]) / 60
    approach_speed = .18 / (source_end-front)
    def final_pose(s):
        shift = (s-source_end)*velocity
        return eye_end + shift + (s-source_end)*approach_speed*forward, aim_end+shift
    eye_front, aim_front = final_pose(front)
    keys = [-75,-43,-12,22,56,78,92,98,front]
    orbit = scene['poses']
    def track(key, waypoints, tangent):
        i=426+keys[0]
        first=loc(orbit[i][key])
        speed=(loc(orbit[i+1][key])-loc(orbit[i-1][key]))/2
        return curve(keys,[first,*waypoints],speed,tangent)
    eye = track('q',[[-9.58,6.18,9.49],[-7.74,5.10,8.38],[-5.11,3.52,6.62],
                     [-2.70,1.88,4.47],[-1.08,.91,2.73],[.02,.39,1.65],
                     [.49,.18,1.13],eye_front],velocity+approach_speed*forward)
    aim = track('aim',[[4.88,1.17,1.94],[2.35,.76,.89],[1.23,.24,.20],
                       [1.34,.09,.025],[1.60,.045,-.18],[1.90,.035,.13],
                       [1.96,.018,.32],aim_front],velocity)
    zoom = PchipInterpolator([-426,-75,-12,56,78,92,98,front],[89,89,86,79,72,63,57,53])
    result=[]
    for k in range(426+finish+1):
        r=k-426
        s=phase(r)
        if s < keys[0]:
            q,at=orbit[k]['q'],orbit[k]['aim']
        else:
            a,b=final_pose(s) if s>=front else (eye(s),aim(s))
            q,at=local(a).tolist(),local(b).tolist()
        result.append(dict(q=q,aim=at,up=[0,1,0],t=(s-78)/60,
                           fov=float(zoom(min(s,front))),ink=float(ease((s-89)/15))))
    (w/'poses.json').write_text(json.dumps(result,separators=(',',':')),'utf8')
    return result

def incoming(meta, mesh):
    # Prior to first contact the intact stress-free surface translates rigidly at 3 m/s.
    raw=gzip.decompress((mesh/meta['packets'][0]['file']).read_bytes())
    n=struct.unpack_from('<I',raw,8)[0]
    h=json.loads(raw[12:12+n])
    def read(key):
        v=h['arrays'][key]
        return np.frombuffer(raw,dtype=v['dtype'],offset=12+n+v['offset'],
                             count=v['bytes']//4).reshape(v['shape'])
    faces=h['faces']
    assert np.all(read('charts')[:faces]==1) and np.sum(read('charts')==1)==faces
    base=read('position')[:faces,:3,:3].copy()
    speed=axis[2]*3
    arrays={k:read(k)[:faces].copy() for k in ['position','labels','material','fields','charts']}
    for k in ['labels','material','fields']:
        arrays[k][:,3:]=arrays[k][:,:3]
    labels=arrays['labels'][:,:3].copy()
    tree=read('tree')[:h['roots'][2]].copy()
    arrays['tree']=tree
    # Old swept bounds enclose all initial triangles. Refit once to eliminate slack.
    for j in range(len(tree)-1,-1,-1):
        a,count,skip=map(int,tree[j,8:11])
        if count:
            points=base[a:a+count].reshape(-1,3)
            tree[j,:3]=points.min(0);tree[j,4:7]=points.max(0)
        else:
            children=[j+1,int(tree[j+1,10])]
            tree[j,:3]=tree[children,:3].min(0);tree[j,4:7]=tree[children,4:7].max(0)
    lo,hi=tree[:,:3].copy(),tree[:,4:7].copy()
    h.update(roots=[-1,0,-1,-1,-1],prisms=faces)
    offset=0
    for k,v in h['arrays'].items():
        a=arrays[k];v.update(offset=offset,bytes=a.nbytes,shape=list(a.shape));offset+=a.nbytes
    packets=[]
    for start_t in np.arange(-8.5,0,.5):
        end_t=start_t+.5
        name=f'incoming-{len(packets):02}.atlas.gz';path=mesh/name
        if not path.exists():
            for block,t in [(slice(0,3),start_t),(slice(3,6),end_t)]:
                arrays['position'][:,block,:3]=base+t*speed
                arrays['position'][:,block,3]=t
                z=labels[:,:,1]-3*t
                arrays['labels'][:,block,1]=z
                arrays['labels'][:,block,0]=np.hypot(z,np.maximum(labels[:,:,2],0))
            tree[:,:3]=np.nextafter((lo+np.minimum(start_t*speed,end_t*speed)).astype('f4'),-np.inf)
            tree[:,4:7]=np.nextafter((hi+np.maximum(start_t*speed,end_t*speed)).astype('f4'),np.inf)
            tree[:,3]=np.nextafter(np.float32(start_t),np.float32(-np.inf))
            tree[:,7]=np.nextafter(np.float32(end_t),np.float32(np.inf))
            h.update(start=start_t,end=end_t)
            head=json.dumps(h,separators=(',',':')).encode();head+=b' '*(-len(head)%4)
            with gzip.open(path,'wb',compresslevel=1) as g:
                g.write(b'PMATLAS1'+struct.pack('<I',len(head))+head)
                for k in h['arrays']:g.write(arrays[k].tobytes())
        packets.append(dict(file=name,start=start_t,end=end_t,roots=h['roots'],prisms=faces,
                            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size))
    meta.update(start=packets[0]['start'],worldBounds=[[-40,-5,-42],[16,10,14]],
                packets=packets+meta['packets'],samples=[p['start'] for p in packets]+meta['samples'])
    meta['bytes']=sum(p['bytes'] for p in meta['packets'])

def build():
    make_poses()
    mesh=w/'mesh-title';mesh.mkdir(exist_ok=True)
    meta=json.loads((prev/'first.json').read_text('utf8'))
    for packet in meta['packets']:
        p=mesh/packet['file']
        if not p.exists():os.link(prev/'mesh-title'/p.name,p)
    incoming(meta,mesh)
    (w/'first.json').write_text(json.dumps(meta,ensure_ascii=False),'utf8')
    for name in ['ink.png','shot.html']:shutil.copyfile(prev/name,w/name)
    renderer=(prev/'render.cjs').read_text('utf8').replace('18716','18717')
    (w/'render.cjs').write_text(renderer,'utf8')
    film=(prev/'film.py').read_text('utf8')
    a=film.index('clips=');b=film.index('def get(',a)
    film=film[:a]+"""clips={'orbit':('第六节_双门环绕接实时俯冲.mp4',0,426),
       'title':('第七节_俯冲断面与标题升格.mp4',426,743)}
"""+film[b:]
    film=film.replace("min(i,946) if which=='title' else i","i").replace("if which!='title' or i<=946:data=","data=")
    (w/'film.py').write_text(film,'utf8')

if __name__=='__main__':build()
