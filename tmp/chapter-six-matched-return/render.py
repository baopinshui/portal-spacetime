from pathlib import Path
import importlib.util
import json
import os
import re
import subprocess
import sys

w = Path(__file__).resolve().parent
uniform = w.parent/'chapter-six-uniform-return'
spec = importlib.util.spec_from_file_location('uniform_return', uniform/'revise.py')
film = importlib.util.module_from_spec(spec)
spec.loader.exec_module(film)
one = film.c
cache = one.parent/'portal-ch6-matched-return'
flat = one.parent/'portal-ch6-gate-pixels/desk'
film.c, film.flat, film.w = cache, flat, w
film.names = [name+'_恒速折返.mp4' for _,_,name in film.cuts]

def setup():
    (cache/'program').mkdir(parents=True, exist_ok=True)
    original = json.loads((film.prev/'route.json').read_text())['frames']
    previous = json.loads((one/'route.json').read_text())
    prior = previous['frames']
    rate = (original[-1]['T'] - prior[0]['T']) * 60 / (len(prior)-1)
    env = dict(os.environ, PORTAL_RETURN_CACHE=str(cache))
    subprocess.run(['node',str(film.base/'flight.cjs'),str(previous['audit']['v']),str(rate)],env=env,check=True)
    subprocess.run([sys.executable,str(film.base/'build_left.py')],env=env,check=True)
    (w/'desk.cjs').write_text((uniform/'desk.cjs').read_text('utf8').replace(one.name,cache.name),'utf8')
    rows = json.loads((uniform/'edits.json').read_text('utf8'))
    live_flat = json.loads((w.parent/'chapter-six-gate-pixels/edits.json').read_text('utf8'))
    rows[0][3] = live_flat[-1][3]
    edits = [[a,b,old,new] for (a,b,_,old),new in zip(rows,film.names)]
    (w/'edits.json').write_text(json.dumps(edits,ensure_ascii=False),'utf8')
    (w/'relink.jsx').write_text((uniform/'relink.jsx').read_text('utf-8-sig').replace(uniform.name,w.name),'utf-8-sig')
    trajectory = json.loads((cache/'route.json').read_text())['frames']
    crossings = [i for i in range(1,len(prior)) if trajectory[i]['state']['chart']!=trajectory[i-1]['state']['chart']]
    turn = max(range(*crossings),key=lambda i:trajectory[i]['loc'][2])
    checks = sorted({0,25,52,75,133,134,424,425,580,620,658,665,668,669,
                     *(i+d for i in [*crossings,turn] for d in [-1,0,1])})
    proof = (uniform/'proof.jsx').read_text('utf-8-sig').replace(one.name,cache.name)
    proof = re.sub(r'var frames=\[.*?\]','var frames='+str([film.start+i for i in checks]),proof)
    (w/'proof.jsx').write_text(proof,'utf-8-sig')
    print(f'fixed rate {rate:.9f}, entry {crossings[0]}, turn {turn}, exit {crossings[1]}')

if __name__=='__main__':
    {'setup':setup,'media':film.media,'preview':film.preview}[sys.argv[1]]()
