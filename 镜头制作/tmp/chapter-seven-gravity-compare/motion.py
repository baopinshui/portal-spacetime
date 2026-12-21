import json
from math import atan2, asin, degrees
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

w = Path(__file__).resolve().parent
root = w.parents[1]
base = json.loads((root / '剪辑/分镜/无限下落/第七节_无限下落_上下门初态.scene.json').read_text('utf8'))
G, C, R = 9.8, 299792458, base['params']['R']
floor = next(o['position'][1] for o in base['objects'] if o['id'] == 'ground')
clearance = .02
radius = base['params']['a']
count = 621


def smooth(k, a, b):
    t = np.clip((k-a)/(b-a), 0, 1)
    return float(t**3 * (10+t*(-15+6*t)))


def seam(k):
    return round(1920 - 960*smooth(k,114,191) - 960*smooth(k,374,555))


def clock(k, origin):
    return max(0., (k-origin)*.48/60)


def camera(eye, target):
    delta = np.asarray(target) - eye
    return dict(mode='static',state=dict(chart=0,pair=0,q=eye.tolist()),
                forward=(delta/np.linalg.norm(delta)).tolist(),up=[0,1,0],coordinateTime=0,properTime=0)


def blend(a,b,f):
    return np.asarray(a)*(1-f)+np.asarray(b)*f


def solve():
    falls = json.loads((w/'falls.json').read_text('utf8'))
    settings = dict(base['settings'],lightSpeed=C,doppler=True,colorShift=True)
    platform = next(o for o in base['objects'] if o['id']=='platformB')
    near = np.array(base['camera']['state']['q'])
    first_target = near + np.array(base['camera']['forward'])*np.linalg.norm(near-[-8.9,.82,0])
    states = {'L':[], 'R':[]}
    for k in range(count):
        for side in states:
            left = side=='L'
            t = clock(k,48 if left else 147)
            sim = k*.48/60
            mouths = [dict(m,center=m['center'].copy(),unitC=C) for m in base['mouths']]
            up = .5*G*t*t if left else 0.
            for m in mouths[:2]:
                m['center'][1] += up
                m['velocity'] = [0,G*t/C if left else 0,0]
            if not left:
                fall=falls[max(0,k-147)]
                for j in range(2):
                    pos,quat,vel=fall['ring'+str(j)]
                    m=mouths[2+j]
                    m['center']=pos
                    m['basis']=Rotation.from_quat(quat).apply(base['mouths'][2+j]['basis']).tolist()
            objects=[]
            for original in base['objects']:
                o=dict(original,position=original['position'].copy(),velocity=[0.,0.,0.])
                if o['id']=='loopClock':
                    o.pop('loopPair')
                    if left:
                        o['position'][2]+=.8*sim
                        o['velocity'][2]=.8/C
                if o['type']=='clock':
                    o['proper']=sim*C
                if not left and o['id'] in fall and not o.get('fixed'):
                    pos,quat,vel=fall[o['id']]
                    o['position']=pos
                    B=Rotation.from_quat(quat).as_matrix().T
                    o['angles']=list(map(degrees,(atan2(B[2,0],B[2,2]),asin(float(np.clip(-B[2,1],-1,1))),atan2(B[0,1],B[1,1]))))
                    o['velocity']=(np.array(vel)/C).tolist()
                objects.append(o)
            if left:
                eye = blend(near,[-17.,-2.48,15.2],smooth(k,0,85))
                target=blend(first_target,[-8.9,.58,0.],smooth(k,0,82))
                target[1]+=up
            else:
                u=smooth(k,374,555)
                eye=blend([-25.5,-.60,24.7],[-18.6,-1.05,16.8],u)
                target=blend([-6.35,.58,.05],[-6.3,.60,0],u)
            shot_settings=settings if left else dict(settings,fov=74-7*u)
            states[side].append(dict(params=base['params'],settings=shot_settings,mouths=mouths,objects=objects,camera=camera(eye,target)))
    return states


if __name__=='__main__':
    data=solve()
    (w/'states.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),'utf8')
    end=data['R'][-1]
    for obj in end['objects']:
        obj['velocity']=[0.,0.,0.]
    (w/'rest.scene.json').write_text(json.dumps(end,ensure_ascii=False,indent=2),'utf8')
    print('separation',end['mouths'][1]['center'][1]-end['mouths'][0]['center'][1], 'rest', [m['center'] for m in end['mouths'][2:]])
