from pathlib import Path
import json
import os
import shutil
import sys

w=Path(__file__).resolve().parent
extended=w.parent/'chapter-seven-sentence-end'
sys.path.insert(0,str(extended))
import shotplan as pre
path=pre.path
motion=path.previous
old=pre.old
first=107400
cue=108142
original_mid=round(path.midpoint)
delay=cue-path.T0-original_mid
cuts=[first]+[k+delay for k in path.boundaries[1:]]
names=['第六节_环绕延长与原机位起冲','第七节_原俯冲通过句末中点','第七节_原俯冲切入与升格']
release=107826-first

def link(src,dest):
    if not dest.exists():os.link(src,dest)

def make():
    original=json.loads((motion/'poses.json').read_text('utf8'))
    retimed=json.loads((old/'poses.json').read_text('utf8'))
    poses=[]
    for k in range(cuts[-1]-first):
        j=k-delay;r=j-426
        if j<0:p=pre.orbit(j)
        elif j<426:p=original[j]
        elif r<234:
            s=path.prior.phase(path.hand_speed(r))
            eye,aim,zoom=path.arrive(s)
            p=dict(q=eye.tolist(),aim=aim.tolist(),t=(s-78)/60,up=[0,1,0],fov=zoom,
                   ink=float(path.ease((s-89)/15)))
        else:p=retimed[j]
        poses.append(p)
    (w/'poses.json').write_text(json.dumps(poses,separators=(',',':')),'utf8')
    for name in ['first.json','ink.png','shot.html']:shutil.copyfile(extended/name,w/name)
    mesh=w/'mesh-title';mesh.mkdir(exist_ok=True)
    for f in (extended/'mesh-title').glob('*.gz'):link(f,mesh/f.name)
    (w/'render.cjs').write_text((extended/'render.cjs').read_text('utf8').replace('18719','18720'),'utf8')
    for folder in ['half','native']:(w/folder).mkdir(exist_ok=True)
    for k in range(release):
        if k<delay:src=extended/'half'/f'f{k+pre.delay-delay:04}.png'
        else:src=motion/'orbit'/f'f{k-delay:04}.png'
        link(src,w/'half'/f'f{k:04}.png')
    for j in range(426,507):link(motion/'title'/f'f{j:04}.png',w/'native'/f'f{j+delay:04}.png')
    for j in range(514,557):link(old/'native'/f'f{j:04}.png',w/'native'/f'f{j+delay:04}.png')
    print('Original-speed path. Inserted frames:',delay,'cuts:',cuts,'new GL ranges:',release,425+delay,507+delay,513+delay)

if __name__=='__main__':make()
