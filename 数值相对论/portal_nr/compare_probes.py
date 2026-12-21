"""Cross-run checks at fixed physical events on the common collar chart."""
import argparse
import json
from pathlib import Path
import numpy as np
if __package__:
    from . import adaptive_io as archive, geometry
else:
    import adaptive_io as archive, geometry

REFERENCE=Path(__file__).with_name('v4_probes.json')


def capture(root):
    rows=[]
    for run,step in [(1,0),(1,256),(1,768),(1,1024),(2,1192),(3,1317)]:
        source=root/f'full_{run:02d}'/f'checkpoint_{step:012d}.npz'
        j,info,data=archive.load_checkpoint(source)
        assert j==step and info['config']['nz']==128
        if not rows:
            meta={k:info[k] for k in ('config','policy','model','D','h_m')}
            dx,dy,dz=info['spacing'][1:]
            xyz=[[0.,0.,0.],[4*dx,-2*dy,0.],[0.,-32*dy,84*dz],
                 [0.,32*dy,84*dz],[1.8,-.24,21*dz]]
        assert all(info[k]==meta[k] for k in meta)
        f=data['metric']
        reader=archive._InitialReader(source,dict(first_step=j,info=info,shape=f.shape))
        reader._cache[j]=f
        values=[]
        ii,jj=np.triu_indices(4)
        for point in xyz:
            a,v=reader.jets(j,point,j)
            g,grad=geometry.metric(*point[:2],info['D'])
            field=np.stack([a[:,0],v[:,0],*a[:,1:].T])
            field[0]+=g[ii,jj]
            field[2:4]+=grad[:,ii,jj]
            if point[0]!=1.8:
                ix=[np.argmin(abs(axis-coord)) for axis,coord in zip(reader.axes,point)]
                raw=f[:,*ix,round(point[2]/dz)]
                np.testing.assert_allclose(np.r_[a[:,0],v[:,0]],raw,rtol=1.e-11,atol=2.e-13)
            values.append(field.tolist())
        rows.append(dict(source=str(source),step=j,tau=archive.time_at(info,j),values=values))
        print('verified',j,rows[-1]['tau'],flush=True)
        del reader,data,f,raw
    obj=dict(**meta,xyz=xyz,axes=['tau','x','y','D*phi'],columns=['g','d_tau','d_x','d_y','d_z'],
             pairs=np.column_stack((ii,jj)).tolist(),rows=rows)
    with REFERENCE.open('x',encoding='utf8') as out:
        json.dump(obj,out,allow_nan=False,indent=1)
    saved=json.loads(REFERENCE.read_text(encoding='utf8'))
    assert obj==saved and np.shape([r['values'] for r in saved['rows']])==(6,5,5,10)
    print('verified 30 events',REFERENCE,REFERENCE.stat().st_size)


def compare(root):
    ref=json.loads(REFERENCE.read_text(encoding='utf8'))
    ii,jj=np.array(ref['pairs']).T
    with archive.Spacetime(root) as st:
        if any(st.info[k]!=ref[k] for k in ('config','D','h_m','model')):
            raise ValueError('different model, initial parameters or coordinates')
        for row in ref['rows']:
            t=row['tau']
            if not st.t_min<=t<=st.t_max:continue
            values=np.array([st.at(t,*p)[:,ii,jj] for p in ref['xyz']])
            err=np.abs(values-row['values'])
            print(json.dumps(dict(v4_step=row['step'],tau=t,max_abs=err.max((0,2)).tolist(),
                                  per_point_max_abs=err.max(2).tolist()),allow_nan=False))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('--capture',action='store_true')
    args=parser.parse_args()
    (capture if args.capture else compare)(args.root)
