from pathlib import Path
from copy import deepcopy
import gzip,json,math,os,struct
import numpy as np

w=Path(__file__).resolve().parent
root=w.parents[1]
assets=root/'examples/extended-results'
engine=root/'elastic-view'
sources={'rel_roll':'02_rel_roll','si_soft_roll':'03_si_soft_roll','si_hard_roll':'04_si_hard_roll'}
eye=np.array([-3.,2.40,10.0])
fps=60
push=44
wh=[640,1080]
def read(p):return json.loads(p.read_text('utf-8-sig'))
def write(p,obj):p.write_text(json.dumps(obj,separators=(',',':'),ensure_ascii=False),'utf8')

def events(case):
    with gzip.open(assets/(case+'.psolid.gz'),'rb') as f:
        n=struct.unpack_from('<I',f.read(12),8)[0];m=json.loads(f.read(n))
        field=m['arrays']['qstrain'];count,nodes,stride=field['shape']
        f.seek(12+n+field['offset'])
        seen=np.zeros(nodes,bool);arrival=[];previous=None;centres=[]
        for j in range(math.ceil((15-m['start'])/m['dt'])+1):
            t=m['start']+j*m['dt']
            q=np.frombuffer(f.read(nodes*stride*4),np.float32).reshape(nodes,stride)[:,:3].astype(float)
            # The two opposite extrema remain centred about the exit axis.
            pos=(q.max(axis=0)+q.min(axis=0))/2
            pos=pos*[1,1,-1]+[m['geometry']['exitX'],0,m['a']-m['L']]
            centres.append([t+np.linalg.norm(pos-eye)/m['c'],pos[2]])
            if previous is not None and not seen.all():
                hit=(~seen)&(previous[:,2]>-m['L'])&(q[:,2]<=-m['L'])
                if hit.any():
                    frac=(-m['L']-previous[hit,2])/(q[hit,2]-previous[hit,2])
                    p=previous[hit]+frac[:,None]*(q[hit]-previous[hit])
                    p[:,0]+=m['geometry']['exitX'];p[:,2]=m['a']
                    arrival.extend(t+(frac-1)*m['dt']+np.linalg.norm(p-eye,axis=1)/m['c'])
                    seen|=hit
            previous=q
        assert seen.all() and np.all(np.diff(np.array(centres)[:,0])>0)
        return dict(first=min(arrival),last=max(arrival),c=m['c']),np.asarray(centres)

def capture(case,timing,centres,length,clear):
    src=engine/('newmetric-'+sources[case]+'_exit');dst=w/case;dst.mkdir(exist_ok=True)
    cfg=read(src/'render.json');old=read(src/'frames.json')
    cfg['resolution']=wh
    t_start=timing['last']-clear/fps
    first,last=old[0],old[-1]
    key=lambda r:r['uniforms']['uEpochSeconds']['args'][0]
    obj=lambda r:next(t for t in r['textures'] if t['unit']==0)
    tables=[np.fromfile(src/obj(r)['file'],np.float32).astype(float) for r in (first,last)]
    rows=[]
    for k in range(length):
        t=t_start+k/fps
        ratio=(t-key(first))/(key(last)-key(first))
        r=deepcopy(first);cam=r['camera'];u=r['uniforms']
        # Track the midpoint visible to this observer. The camera stays above the A axis.
        z=np.interp(t,centres[:,0],centres[:,1])
        focus=np.array([-3.,.78,max(.3,z)])
        f=focus-eye;f/=np.linalg.norm(f);right=np.cross(f,[0.,1.,0.]);right/=np.linalg.norm(right)
        rest=np.stack([right,np.cross(right,f),f]);E=np.c_[np.zeros(3),rest]
        cam.update(mode='static',U=[1.,0.,0.,0.],E=E.tolist(),properTime=t*timing['c'],coordinateTime=t*timing['c'])
        cam['state']['q']=eye.tolist()
        for name,value in zip(['uCamQ','uCamRight','uCamUp','uCamForward'],[eye,*E]):u[name]['args']=[value.tolist()]
        u['uCamRest']['args']=[False,rest.flatten().tolist()];u['uTanHalfFov']['args']=[.235]
        u['uProperScreenAspect']['args']=[wh[1]/wh[0]]
        u['uFogDistance']['args']=[0];u['uSolidCut']['args'][0][2]=1.
        for name in ('uCenters[0]','uClocks[0]','uProperRanges[0]'):
            a,b=[np.array(fr['uniforms'][name]['args']) for fr in (first,last)]
            u[name]['args']=(a+ratio*(b-a)).tolist()
        st,dt,_,scale=u['uSolidTime']['args'][0];index=math.floor((t-st)/dt)
        u['uSolidFrame']['args']=[index];u['uEpochSeconds']['args']=[t];u['uSolidTime']['args']=[[st,dt,t-st-index*dt,scale]]
        tex=deepcopy(obj(first));tex['file']=f'obj-{k:04}.bin'
        (tables[0]+ratio*(tables[1]-tables[0])).astype('float32').tofile(dst/tex['file'])
        r['textures']=[tex];rows.append(r)
    rows[0]['textures']=[tex for tex in cfg['textures'] if tex['unit']!=0]+rows[0]['textures']
    for name in {tex['file'] for tex in cfg['textures']+cfg['cutTextures']}|{'solid.frag'}:
        if not (dst/name).exists():os.link(src/name,dst/name)
    cfg['uniforms']=rows[0]['uniforms'];write(dst/'render.json',cfg);write(dst/'frames.json',rows)
    return t_start

if __name__=='__main__':
    data={case:events(case) for case in sources}
    clear=push+12+math.ceil(fps*max(t['last']-t['first'] for t,z in data.values()))
    length=clear+300;plan={}
    for case,(t,z) in data.items():
        start=capture(case,t,z,length,clear);plan[case]={**t,'start':start,'firstFrame':math.ceil(fps*(t['first']-start))}
    write(w/'timing.json',dict(clear=clear,frames=length,push=push,eye=eye.tolist(),cases=plan))
    print((w/'timing.json').read_text(),flush=True)
