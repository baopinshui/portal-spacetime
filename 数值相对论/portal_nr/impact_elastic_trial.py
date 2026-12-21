"""Short CPU checks for the energetic collision law. No metric feedback."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
from time import perf_counter
import numpy as np
if __package__:
    from . import impact_elastic_trace as law,impact_mesh as mesh,impact_expand
    from .impact_throat import Throat
else:
    import impact_elastic_trace as law,impact_mesh as mesh,impact_expand
    from impact_throat import Throat


def folded(depth):
    """Fix the total depth, tangent labels, wall layout and quadrature."""
    return mesh.Mesh(.003,round(.0012/depth),depth,8,28,.006,0.,.010,True,'sbp',.025,4,
             np.deg2rad(8.),radial_scale=1.3,radial_power=.85,wall_spacing=.0003,
             surface_quadrature=True,normal_inertia=True)


def tilted():
    return mesh.Mesh(.003,6,.0003,5,16,.006,0.,.014,True,wall=3,surface_quadrature=True,
                     normal_inertia=True)


def _incoming(u,x,h,origin):
    if u is not None:raise ValueError('this diagnostic requires a vanishing metric remainder')
    return np.zeros((len(x),4,4)),np.zeros((len(x),3,4,4))


def run(layout,target=(.00012,.00018),cfl=.2,dt_max=None,progress=0,history=None,observer=None,pair=None,*,
        thermal=False,heat_rate=.25,heat_length=None):
    if pair is None:pair=Throat()
    m=mesh.Volume(pair,impact_expand.plan(pair,layout,target[-1]))
    m.gather=_incoming
    Y=law.seed(m,thermal)
    impact_total=np.zeros(2)
    counts=np.zeros((2,4),np.int64)
    wave_total=np.zeros(2)
    if thermal and heat_rate:
        if __package__:from .impact_heat_wave import wave
        else:from impact_heat_wave import wave
    t=0.
    err=power=gap=energy=peak=clock=0.
    start=perf_counter()
    count=0
    self_hits=[0,0]
    records=[[],[]]
    summary=[]
    origin=np.zeros(3)
    output=dict(mesh=asdict(m.mesh),cfl=cfl,dt_max=dt_max,samples=summary,events=records,
                chart='central' if layout.tangent else 'outer',
                target=list(target),background='two moving incident metrics, zero GH remainder',
                event_columns=['ct_m','lower_signed_Jz_over_h_squared'],
                event_rows='one array for each signed phase, including same-side impacts')
    if thermal:output.update(thermal=True,heat_rate=heat_rate)
    if heat_length is not None:
        if not thermal or not (np.isfinite(heat_length) and heat_length>0.):raise ValueError('invalid heat length')
        output.update(heat_length=heat_length,heat_stencil='partial_edge')
    if history is not None:
        if thermal:raise ValueError('cold history has no thermal state')
        with np.load(history,allow_pickle=False) as f:
            Y=tuple(f[name].copy() for name in ('D','P','slip','pi'))
            t=float(f['t'])
        if t>=target[0] or any(x.shape!=q.shape for x,q in zip(Y,law.seed(m))):
            raise ValueError('incompatible sample offset or material grid')
        output.update(source=str(history),t_start=t)
    try:
        for end in target:
            while t<end:
                K1,aux1,r,E=law.stage(m,t,Y,origin,None)
                dt=min(end-t,cfl/r,dt_max or np.inf)
                mid,L=law.first(m,t,Y,dt,K1,aux1)
                K2,aux2,_,_=law.stage(m,t+.5*dt,mid,origin,None)
                Y,R=law.second(m,t,Y,dt,mid,K2,aux2,origin,None,L)
                if thermal:
                    for half in (L,R):
                        counts+=np.stack([k['contact_counts'] for k in half])
                        impact_total+=law.BETA*np.asarray([(k['heat_gain']*m.vol[...,0]).sum() for k in half])
                    if heat_rate:
                        Y,wr=wave(m,t+dt,Y,origin,None,dt,heat_rate,length=heat_length)
                        wave_total+=wr['heat_added']
                if observer is not None:observer(m,t,dt,L,R)
                energy=max(energy,float(abs(E).max()))
                for j in range(2):
                    for h,k in enumerate((L[j],R[j])):
                        events=k['events']
                        times=t+h*dt*.5+events[:,12]
                        weights=(-1+2*j)*events[:,11]*events[:,10]/pair.h**2
                        weights[k['same_side']]=0.
                        if abs(weights.sum()-k['impulse'])>1.e-13*abs(weights).sum():
                            raise ArithmeticError('inconsistent signed impulse')
                        self_hits[j]+=int(k['same_side'].sum())
                        records[j].extend(np.column_stack((times,weights)).tolist())
                        power=max(power,float(abs(k['event_work'].sum(axis=1)).max(initial=0.)))
                        gap=min(gap,k['gap'])
                        peak=max(peak,k['max_speed'])
                        err=max(err,k['error'])
                t=end if dt==end-t else t+dt
                count+=1
                if progress and count%progress==0:
                    print('stage',count,t,dt,peak,energy,len(records[0]),flush=True)
            K,aux,_,E=law.stage(m,t,Y,origin,None)
            energy=max(energy,float(abs(E).max()))
            xyz=m.xface+t*m.v0[...,0,:]+aux[0]
            v=m.v0[...,0,:]+K[0][...,0,:]+K[2]
            top=float(np.linalg.norm(v,axis=-1).max())
            # Both backgrounds enter the physical norm at the actual face.
            g=mesh.geom.cold(pair,t,xyz,-1)[0]+(mesh.geom.cold(pair,t,xyz,1)[0]-mesh.geom.ETA)
            gamma,gi,beta,a2,_=law.mat._metric(g)
            z=v+beta
            beta2=law.mat._dot(z,law.mat._mv(gamma,z))/a2
            clock=float(np.sqrt(beta2.max()))
            if not clock<1.:raise ArithmeticError('non-timelike face at sample')
            peak=max(peak,top)
            row=dict(t=t,step=count,seconds=perf_counter()-start,n=[len(v) for v in records],
                     self_hits=list(self_hits),
                     J=[sum(k for t0,k in v) for v in records],gap=gap,coordinate_peak=peak,
                     sample_speed=clock,work_error=power,energy=energy,impulse_defect=err)
            idx=np.unravel_index(beta2.argmax(),beta2.shape)
            row['fastest_vertex']=[int(x)for x in idx]
            row['surface_gamma_by_radial_index']=(1./np.sqrt(1.-beta2.max(axis=(0,1,3)))).tolist()
            jac=np.linalg.det(aux[2])/np.linalg.det(m.q0)
            row['minimum_jacobian_by_radial_index']=jac.min(axis=(0,1,3,4)).tolist()
            if thermal:
                h2=pair.h**2
                row.update(contact_counts=counts.tolist(),impact_heat=(impact_total/h2).tolist(),wave_heat=(wave_total/h2).tolist(),
                           stored_heat=(law.stored(m,Y)/h2).tolist(),
                           peak_heat=np.maximum(Y[4].max(axis=(1,2,3,4)),Y[5].max(axis=(1,2,3))).tolist())
            if __package__:from .impact_macro import motion
            else:from impact_macro import motion
            row['motion']=motion(m,Y[0],Y[1])
            dv=K[0]
            edges=[dv[:,:,-1],dv[:,:,:,(0,-1)],dv[...,-1,:]]
            if m.mesh.wall:edges.append(dv[:,:,0])
            row['matter_guard']=max(float(np.abs(v).max()) for v in edges)
            summary.append(row)
            print(json.dumps(row,allow_nan=False),flush=True)
    except (ValueError,ArithmeticError) as ex:
        output['failure']=dict(t=t,step=count,reason=str(ex))
        print(output['failure'],flush=True)
    return output


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    p.add_argument('depth',type=float,help='metres, use 0 for the 30 degree case')
    p.add_argument('--cfl',type=float,default=.2)
    p.add_argument('--dt',type=float)
    p.add_argument('--times',type=float,nargs='+',help='sample values of c t in metres')
    p.add_argument('--thermal',action='store_true')
    p.add_argument('--heat-rate',type=float,default=.25)
    p.add_argument('--heat-length',type=float)
    a=p.parse_args()
    if a.out.exists():p.error('supply an unused output name')
    times=(.00012,.00018) if a.depth else (.000002,.000004,.000006,.00012,.00018)
    r=run(folded(a.depth) if a.depth else tilted(),cfl=a.cfl,dt_max=a.dt,progress=50,
          target=a.times or times,thermal=a.thermal,heat_rate=a.heat_rate,heat_length=a.heat_length)
    with a.out.open('x') as f:json.dump(r,f,indent=2,allow_nan=False)
