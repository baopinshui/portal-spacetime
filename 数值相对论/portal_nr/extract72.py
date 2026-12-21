"""Endpoint-only FP32 working copies, checked against independently decoded tiles."""
from pathlib import Path
import json,sys,time,shutil,zlib
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import adaptive_io as io
import render_cache as codec
import geometry
from numba import njit

HERE=Path(__file__).resolve().parent
LOG=HERE/'logs/full_15/film'
WORK=Path('E:/portal_v72_render')
CACHE=WORK/'knots'
SRC=Path('E:/portal_nr')
H=.60/np.pi
D=2/H
BRANCH=[5,6,7,8,9,11,14,15]
def plan():
    nodes={}
    for number in BRANCH:
        root=SRC/f'full_{number:02d}'
        for segment in sorted(root.glob('segment_*')):
            step=int(segment.name.split('_')[-1])
            nodes={k:v for k,v in nodes.items() if k<step}
            nodes[step]=segment
    src={}
    starts=sorted(nodes)
    for start,end in zip(starts,starts[1:]+[2114]):
        with io._GridReader(nodes[start],2) as g:
            assert g.first==start and g.last>=end-1
            assert g.info['h_m']==H and g.shape[-1]==128
            for j in g._steps+([2113] if end==2114 else []):
                if j<end:
                    src[j]=dict(step=j,tau=io.time_at(g.info,j),axes_xy=g.info['axes_xy'],grid=start,
                      source=str(nodes[start]),file=f'k{j:04d}.zst',D=D,h_m=H,dz=2*np.pi*D/128,
                      shape=[*g.shape[1:],20],original_adm=bool(g.info.get('adm_transfer')))
    # Spatial splines and RK3 past light cones share the same physical knots.
    knots=[]
    candidates=list(src)
    for j,j1 in zip(candidates,candidates[1:]+[2113]):
        maxgap=.045 if j<1024 else .029 if j<1210 else .018 if j<1417 else .010 if j<1650 else .006
        if (j in starts or j==2113 or src[j1]['tau']-knots[-1]['tau']>maxgap or
            (j<1206 and j-knots[-1]['step']>=8) or (j>=1206 and j-knots[-1]['step']>=18)):
            knots.append(src[j])
    assert knots[0]['tau']==0 and abs(knots[-1]['tau']*H-1.3648268799320982)<1e-13
    assert np.all(np.diff([k['tau'] for k in knots])>0)
    return knots

def load(j):
    return codec.load_frame(CACHE/f'k{j:04d}.zst',workers=4)
def run():
    knots=plan()
    CACHE.mkdir(parents=True,exist_ok=True)
    (WORK/'frames').mkdir(exist_ok=True)
    name=LOG/'plan.json'
    if name.exists() and json.loads(name.read_text())!=knots:raise ValueError('plan changed')
    name.write_text(json.dumps(knots,separators=(',',':')))
    print('count',len(knots),'steps',[r['step'] for r in knots],flush=True)
    tic=time.perf_counter()
    with ThreadPoolExecutor(5) as pool:
        order=[-1,0]+list(range(1,len(knots)-1))
        for n,k in enumerate(order):
            r=knots[k]
            j=r['step']
            path=CACHE/r['file']
            if path.exists():continue
            if shutil.disk_usage(WORK).free<220*1024**3:raise OSError('simulation reserve')
            with io._GridReader(Path(r['source']),2) as g:
                base=j if j in g._paths else g._steps[-1]
                t=time.perf_counter()
                v=codec._window(g,base,[j],pool)[j]
                td=time.perf_counter()
                axes=g.axes
                if not np.isfinite(v).all():raise ArithmeticError(j)
                # Representative upper bound on the unrepresented far collar.
                mask=(abs(axes[0])[:,None]>4.1)|(abs(axes[1])[None,:]>4.1)
                far=max((float(abs(v[i,mask[i],:,:10]).max(initial=0.)) for i in range(len(mask))),default=0.)
                packed=codec._save_zstd(v,g._window.meta['quanta'],pool)
                tc=time.perf_counter()
                tmp=path.with_suffix('.work')
                tmp.write_bytes(packed)
                tmp.replace(path)
                rec=dict(step=j,t=r['tau']*H,shape=list(v.shape),crc32=zlib.crc32(v),size=len(packed),
                         far_max=far,decode=td-t,pack=tc-td,elapsed=time.perf_counter()-tic)
                if j in (0,2113):assert rec['crc32']==zlib.crc32(load(j))
                with (LOG/'knots.jsonl').open('a') as f:print(json.dumps(rec),file=f)
                print('ready',n+1,len(knots),j,len(packed),round(td-t,2),round(tc-td,2),round(time.perf_counter()-tic,2),flush=True)
                del packed,v
if __name__=='__main__':run()
