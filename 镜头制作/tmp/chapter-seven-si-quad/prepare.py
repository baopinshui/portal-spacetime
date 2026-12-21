import gzip
import json
import math
import os
import struct
from copy import deepcopy
from pathlib import Path

import numpy as np

w = Path(__file__).resolve().parent
root = w.parents[1]
engine = root / 'elastic-view'
former = w.parent / 'chapter-seven-exit-five'
turn, push, blend_in, blend_out = 144, 40, 15, 64
SI = 299792458

def read(p):
    return json.loads(p.read_text('utf-8-sig'))

def write(p, value):
    p.write_text(json.dumps(value, separators=(',', ':')), 'utf8')

def ease(x):
    u = np.clip(x, 0, 1)
    return u**3 * (10 - 15*u + 6*u*u)

def unit(v):
    return v / np.linalg.norm(v)

rig = read(engine / 'newmetric-00_rel_center_overview/render.json')['incomingIsometry']
rot, offset = np.array(rig['rotation']), np.array(rig['translation'])
old_left = read(former / 'view_exit/frames.json')[-1]
old_right = read(former / 'tail_entry/frames.json')[-1]

def exit_time(case):
    with gzip.open(root / 'examples/extended-results' / (case + '_center.psolid.gz'), 'rb') as fp:
        n = struct.unpack_from('<I', fp.read(12), 8)[0]
        m = json.loads(fp.read(n))
        a = m['arrays']['qstrain']
        fp.seek(n + 12 + a['offset'])
        count, nodes, stride = a['shape']
        seen = np.zeros(nodes, bool)
        prev = None
        for j in range(count):
            z = np.frombuffer(fp.read(nodes*stride*4), np.float32).reshape(nodes, stride)[:, 2].astype(float)
            if prev is not None:
                passing = (~seen) & (prev > -m['L']) & (z <= -m['L'])
                if passing.any():
                    fraction = (-m['L']-prev[passing])/(z[passing]-prev[passing])
                    last = m['start'] + (j-1+max(fraction))*m['dt']
                    seen |= passing
                    if seen.all():
                        return last
            prev = z
    raise ValueError('Incomplete exit: ' + case)

def set_camera(row, q, U, E, rest, tan, mode):
    c, u = row['camera'], row['uniforms']
    c['state']['q'] = np.asarray(q).tolist()
    c.update(U=U.tolist(), E=E.tolist(), mode=mode)
    for key, value in zip(('uCamQ','uCamU','uCamRight','uCamUp','uCamForward'), (q,U,*E)):
        u[key]['args'] = [np.asarray(value).tolist()]
    u['uCamRest']['args'] = [False, rest.ravel().tolist()]
    u['uTanHalfFov']['args'] = [float(tan)]
    u['uFogDistance']['args'] = [0]

def static(row, q, rest, tan):
    set_camera(row,q,np.array([1.,0.,0.,0.]),np.column_stack([np.zeros(3),rest]),rest,tan,'static')

def rest_of(row):
    return np.array(row['uniforms']['uCamRest']['args'][1]).reshape(3,3)

pitch = np.deg2rad(24)
tilt = np.array([[1,0,0],[0,np.cos(pitch),np.sin(pitch)],[0,-np.sin(pitch),np.cos(pitch)]])

def right_follow(r, incoming, tan):
    src = r['camera']
    q = np.array(src['state']['q'])
    U, E, rest = np.array(src['U'],float), np.array(src['E'],float), rest_of(r)
    if incoming:
        q = rot*q + offset
        U[1:] *= rot
        E[:,1:] *= rot
        rest *= rot
    set_camera(r,q,U,tilt@E,tilt@rest,tan,'free')

left_q = np.array(old_left['camera']['state']['q'])
left_rest = rest_of(old_left)
start_q = np.array(old_right['camera']['state']['q'])
start_rest = rest_of(old_right)
right_first = read(engine/'newmetric-soft_entry/frames.json')[0]
right_follow(right_first,True,1.455009)
end_q = np.array(right_first['camera']['state']['q'])
end_rest = rest_of(right_first)

def right_path(k):
    t = k/(turn-1)
    s = ease(t)
    q = start_q + (end_q-start_q)*s
    # Approach B from outside, along the clear side in front of both mouths.
    q[2] += 1.65*math.sin(math.pi*s) + old_right['camera']['U'][3]*(turn/60)*t*(1-t)**3
    q[1] += .6*math.sin(math.pi*s)
    a0,a1 = (math.atan2(b[2,0],-b[2,2]) for b in (start_rest,end_rest))
    angle = a0 + ((a1-a0)%(2*math.pi)-2*math.pi)*s
    elev = (1-s)*math.asin(start_rest[2,1]) + s*math.asin(end_rest[2,1])
    forward = np.array([math.sin(angle)*math.cos(elev),math.sin(elev),-math.cos(angle)*math.cos(elev)])
    right = unit(np.cross(forward,[0.,1.,0.]))
    return q,np.stack([right,np.cross(right,forward),forward])

def prepare(dest, src, config, rows):
    dest.mkdir(exist_ok=True)
    rows[0]['textures'] = [t for t in config['textures'] if t['unit'] != 0] + [t for t in rows[0]['textures'] if t['unit']==0]
    config['uniforms'] = rows[0]['uniforms']
    config['incomingIsometry'] = rig
    names = {t['file'] for t in config['textures'] + config['cutTextures']}
    names.update(t['file'] for r in rows for t in r['textures'])
    for name in names | {'solid.frag'}:
        if not (dest/name).exists():
            os.link(src/name,dest/name)
    write(dest/'frames.json',rows)
    write(dest/'render.json',config)

def quad(case,side,length):
    src = engine / f'newmetric-{case}_{side}'
    config = read(src/'render.json')
    config['resolution'] = [960,540]
    rows = read(src/'frames.json')[:length]
    before_throat=True
    for row in rows:
        if side=='exit':
            static(row,left_q,left_rest,1.00)
        else:
            if row['camera']['state']['chart'] != 0:
                before_throat=False
            right_follow(row,before_throat,.96)
    prepare(w/f'{case}-{side}-quadrant',src,config,rows)

def transition(case,side):
    # Full-height narrow views, retaining the preceding horizontal framing.
    src = engine / f'newmetric-{case}_{side}'
    dest = w/f'reset-{case}_{side}'
    dest.mkdir(exist_ok=True)
    config = read(src/'render.json')
    frames = read(src/'frames.json')
    first, final = frames[0],frames[-1]
    def obj(row):
        return next(t for t in row['textures'] if t['unit']==0)
    def epoch(row):
        return row['uniforms']['uEpochSeconds']['args'][0]
    table = [np.fromfile(src/obj(row)['file'],np.float32).astype(float) for row in (first,final)]
    old = old_left if side=='exit' else old_right
    rows=[]
    for k in (range(blend_out+1) if case=='rel' else range(blend_in,turn)):
        r=deepcopy(first)
        u=r['uniforms']
        tt=epoch(old)+k/60 if case=='rel' else epoch(first)
        phase=(tt-epoch(first))/(epoch(final)-epoch(first))
        for key in ('uCenters[0]','uClocks[0]','uProperRanges[0]'):
            a,b=(np.asarray(fr['uniforms'][key]['args'],float) for fr in (first,final))
            u[key]['args']=(a+phase*(b-a)).tolist()
        u['uEpochSeconds']['args']=[tt]
        start,dt,_,scale=u['uSolidTime']['args'][0]
        idx=math.floor((tt-start)/dt)
        u['uSolidFrame']['args']=[idx]
        u['uSolidTime']['args']=[[start,dt,tt-start-idx*dt,scale]]
        c=r['camera']
        c.update(coordinateTime=tt*(SI if case=='soft' else 1.),properTime=tt*(SI if case=='soft' else 1.))
        old_tan=old['uniforms']['uTanHalfFov']['args'][0]
        tan=old_tan+((2.00 if side=='exit' else 1.92)-old_tan)*ease((k-65)/78)
        if side=='exit':
            static(r,left_q,left_rest,tan)
        else:
            q,rest=right_path(k)
            beta0=np.array(old['camera']['U'][1:])/old['camera']['U'][0]
            beta=beta0*(1-ease(k/38)) if case=='rel' else np.zeros(3)
            gamma=1/math.sqrt(1-beta@beta)
            U=np.r_[gamma,gamma*beta]
            E=np.column_stack([gamma*(rest@beta),rest+gamma**2/(gamma+1)*np.outer(rest@beta,beta)])
            set_camera(r,q,U,E,rest,tan,'free' if k<38 else 'static')
        texture=obj(r)
        if case=='rel':
            texture['file']=f'obj-{k}.bin'
            (table[0]+(table[1]-table[0])*phase).astype('float32').tofile(dest/texture['file'])
        r['textures']=[texture]
        rows.append(r)
    prepare(dest,src,config,rows)

if __name__=='__main__':
    clear={s:exit_time(s) for s in ('soft','hard')}
    frames=math.ceil((max(clear.values())+3)*60)+300
    write(w/'timing.json',dict(turn=turn,push=push,blend_in=blend_in,blend_out=blend_out,frames=frames,clear=clear))
    assert np.allclose(right_path(0)[1],start_rest) and np.allclose(right_path(turn-1)[1],end_rest)
    for side in ('exit','entry'):
        for case in ('soft','hard'):
            quad(case,side,frames)
        for case in ('rel','soft'):
            transition(case,side)
    print(clear,frames)
