from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

w = Path(__file__).resolve().parent
original = w.parent / 'chapter-seven-gravity-compare'
root = w.parents[1]
sys.path.insert(0, str(original))
import motion

origin = 123086
start = 123416
join = 123707
focus = 123867
end = 124472


def turn(frame):
    # Integrate the angular speed with one second of easing at each end.
    length = focus-start
    ramp = 60
    t = np.clip(frame-start, 0, length)
    def accrued(x):
        u = x/ramp
        return ramp * (u**3-.5*u**4)
    if t < ramp:
        distance = accrued(t)
    elif t > length-ramp:
        distance = length-ramp-accrued(length-t)
    else:
        distance = t-ramp/2
    return np.radians(31) * distance / (length-ramp)


def prepare():
    # Reuse exactly the low-speed shot's release and collision solver past its old cut.
    driver = (original/'drop.cjs').read_text('utf8').replace("require('./rapier.cjs.js')", "require('../chapter-seven-gravity-compare/rapier.cjs.js')").replace('i<551','i<1330')
    (w/'drop.cjs').write_text(driver,'utf8')
    release = json.loads((original/'release.json').read_text('utf8'))
    subprocess.run(['node', w/'drop.cjs', *map(str,release)], check=True)
    old_falls=json.loads((original/'falls.json').read_text('utf8'))
    extended=json.loads((w/'falls.json').read_text('utf8'))
    assert extended[:len(old_falls)] == old_falls
    motion.w = w
    motion.count = end-origin
    # Only the left pane takes its pixels from the previous shot's existing native frames.
    data = motion.solve()['R']
    previous = json.loads((original/'states.json').read_text('utf8'))['R']
    assert data[start-origin] == previous[start-origin] and data[join-origin-1] == previous[-1]
    axis = np.array(data[0]['mouths'][0]['center'])
    center = (axis+np.array(data[0]['mouths'][1]['center']))/2
    for a in range(start,end):
        k=a-origin
        st=data[k]
        cam=st['camera']
        theta=turn(a)
        c,s=np.cos(theta),np.sin(theta)
        rotation=np.array([[c,0,s],[0,1,0],[-s,0,c]])
        eye=np.array(cam['state']['q'])
        u=motion.smooth(k,374,555)
        target=motion.blend([-6.35,.58,.05],[-6.3,.60,0],u)
        target=motion.blend(target,center,motion.smooth(a,start,focus))
        st['camera']=motion.camera(axis+rotation@(eye-axis),axis+rotation@(target-axis))
    (w/'states.json').write_text(json.dumps({'R':data[start-origin:]},separators=(',',':')),'utf8')
    (w/'rest.scene.json').write_text(json.dumps(data[-1],ensure_ascii=False,indent=2),'utf8')
    r=(original/'render.cjs').read_text('utf8')
    r=r.replace("path.join(dir,'scene.js')","path.join(dir,'../chapter-seven-gravity-compare/scene.js')")
    r=r.replace('[0,82,150,191,235,300,374,442,522,555,620]', '[0,80,180,290,400,450,520,1055]').replace('length:621','length:states.R.length')
    r=r.replace("['L','R']", "['R']").replace("        if((side==='R'&&k<=114)||(side==='L'&&k>=555))continue;",'')
    (w/'render.cjs').write_text(r,'utf8')


if __name__=='__main__':
    prepare()
