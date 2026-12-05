"""Horizontal diameter, x-s plane strain, with an exactly cut triangular mesh."""
import argparse
import json
import os
from pathlib import Path
import time

import h5py
import numpy as np
from run import initial
from cuda_backend import CudaBody, cp
from storage import exclusive_output, save_json

DIAG_HZ, FRAME_HZ = 240, 60
PROFILE_TIMES = (0., .4, .8)
PROBE_X = (0., .25, .38)
DEFAULT = Path("E:/传送门计算结果/零厚中心水平直径-20261128")


def mesh(n):
    axis=np.linspace(-.44,.44,n+1)
    x,s=np.meshgrid(axis,axis,indexing="ij")
    ref=np.column_stack((x.ravel(),np.zeros(x.size),s.ravel()))
    ix,iz=np.indices((n,n))
    a=(ix*(n+1)+iz).ravel(); b=a+n+1; c=b+1; d=a+1
    even=((ix+iz).ravel()%2)==0
    ids=np.stack((np.stack((a,b,np.where(even,c,d)),axis=1),
                  np.stack((np.where(even,a,b),c,d),axis=1)),axis=1).reshape(-1,3).astype("i")
    edges=ref[ids[:,1:]][:,:,[0,2]]-ref[ids[:,0]][:,[0,2]][:,None,:]
    g=np.linalg.inv(edges).transpose(0,2,1)
    grad=np.zeros((len(ids),3,3))
    grad[:,:,[0,2]]=np.concatenate((-g.sum(axis=1,keepdims=True),g),axis=1)
    return ref,ids,grad


def locate(nodes,ids,x_samples,s_samples):
    """Locate probes in pure triangles; cut triangles cannot supply separate traces."""
    x=nodes[ids,0]; s=nodes[ids,2]
    xmin,xmax=x.min(axis=1),x.max(axis=1)
    smin,smax=s.min(axis=1),s.max(axis=1)
    selected=[]; weights=[]
    for x0 in x_samples:
        strip=np.flatnonzero((xmin<=x0)&(x0<=xmax))
        for s0 in s_samples:
            select=strip[(smin[strip]<=s0)&(s0<=smax[strip])]
            select=select[(smin[select]>0) if s0>0 else (smax[select]<0)]
            xx=x[select];ss=s[select]
            dx=xx[:,1:]-xx[:,:1];ds=ss[:,1:]-ss[:,:1]
            det=dx[:,0]*ds[:,1]-dx[:,1]*ds[:,0]
            u=((x0-xx[:,0])*ds[:,1]-(s0-ss[:,0])*dx[:,1])/det
            v=(dx[:,0]*(s0-ss[:,0])-ds[:,0]*(x0-xx[:,0]))/det
            bary=np.stack((1-u-v,u,v),axis=1)
            hit=np.flatnonzero(bary.min(axis=1)>=-1e-12)
            selected.append(select[hit[0]] if hit.size else -1)
            weights.append(bary[hit[0]] if hit.size else (0.,0.,0.))
    return np.asarray(selected,"i"),np.asarray(weights,"d")


def simulate(folder,n,step_hz,start=-2.,end=2.):
    if n<2 or step_hz%DIAG_HZ or not start<end:
        raise ValueError("Use a positive multiple of the diagnostic sample rate")
    folder.mkdir(parents=True,exist_ok=True)
    final=folder/"diameter.h5";partial=folder/"diameter.partial.h5"
    if final.exists() or partial.exists():raise FileExistsError(folder)
    ref,ids,grad=mesh(n)
    centers=ref[ids].mean(axis=1)
    q,v=initial(ref,start,1.)
    if q[:,2].min()<=0:raise ValueError("Start before first contact")
    z=np.zeros((len(ids),3,10));z[:,:,:9]=np.eye(3).ravel()
    gpu=CudaBody(ids,grad,np.column_stack((q,v)),z,1.,.4,3.)
    balance=gpu.module.get_function("balances")
    traces=gpu.module.get_function("sample_traces")
    totals=cp.empty((len(ids),6),dtype="d")
    grid=((len(ids)+127)//128,)
    interior=cp.asarray(np.max(abs(centers[:,[0,2]]),axis=1)<.40)
    step=1/step_hz;h=.88/n
    times=start+np.arange(round((end-start)*DIAG_HZ)+1)/DIAG_HZ
    stride=DIAG_HZ//FRAME_HZ;frames=times[::stride]
    profile_index={round((t-start)*DIAG_HZ):k for k,t in enumerate(PROFILE_TIMES)}
    probe_s=np.r_[np.linspace(-.13,.13,157),-4*h,-2*h,2*h,4*h]
    cfg=dict(n=n,triangles=len(ids),dt=step,frame_hz=FRAME_HZ,diagnostic_hz=DIAG_HZ,
             start=start,end=end,c=1.,mouth_speed=.4,axis_distance=3.,offset=0.,aperture_radius=2.,
             fracture=False,plane="y=0; q_y=Y, F_yY=1; unit reference depth; free x,s edges",
             method="P1 triangles, exact area cut, SSPRK3, float64",device=gpu.device_name)
    save_json(folder/"config.json",cfg)
    tic=time.perf_counter();integrating=False;ever_cut=False;exited=None;first=None
    with h5py.File(partial,"x") as f:
        f.attrs["configuration"]=json.dumps(cfg)
        f["reference_xs"]=ref[:,[0,2]]; f["triangles"]=ids
        f["time"]=frames;f["diagnostic_time"]=times
        f["profile_time"]=PROFILE_TIMES;f["profile_x"]=PROBE_X;f["profile_s"]=probe_s
        def movie(name,shape):
            return f.create_dataset(name,(len(frames),*shape),dtype="f8",chunks=(1,*shape),compression="lzf",shuffle=True)
        positions=movie("x_s_vx_vs",(len(ref),4))
        stresses=movie("stress_over_density_xx_yy_ss_xs",(len(ids),4))
        stretches=movie("principal_stretches",(len(ids),3))
        bal=f.create_dataset("balance",(len(times),6),dtype="f8")
        bal.attrs["columns"]="p_x,p_s,bulk_force_x,bulk_force_s,seam_force_s,canonical_energy"
        peak=f.create_dataset("peak",(len(times),5),dtype="f8")
        peak.attrs["columns"]="signed_abs_peak,reference_X,reference_S,current_centroid_s,interior_abs_peak"
        prof=f.create_dataset("pure_side_profiles",(len(PROFILE_TIMES),len(PROBE_X),len(probe_s),8),dtype="f8",fillvalue=np.nan)
        prof.attrs["columns"]="coordinate_vx,coordinate_vs,eulerian_vs,min_specific_principal_stress,max_specific_principal_stress,material_front_speed,tangential_momentum_flux,energy_flux"
        for i,t in enumerate(times):
            if i:
                if not integrating:
                    q,v=initial(ref,t,1.)
                    if q[:,2].min()>0:gpu.qv.set(np.column_stack((q,v)))
                    else:integrating=True
                if integrating:gpu.steps(step,step_hz//DIAG_HZ)
            balance(grid,(128,),(gpu.ids,gpu.grad,gpu.qv,gpu.z,totals,gpu.ne))
            bal[i]=totals.mean(axis=0).get()
            gpu.fields(grid,(128,),(gpu.ids,gpu.grad,gpu.qv,gpu.z,gpu.stress,gpu.stretch,gpu.peaks,
                                    gpu.speeds,gpu.bad,gpu.ne,np.float64(1.)))
            if gpu.bad.get()[0]:raise ArithmeticError(f"Invalid material/geometry at {t=}, {n=}")
            j=int(cp.argmax(abs(gpu.peaks)))
            peak[i]=[float(gpu.peaks[j]),centers[j,0],centers[j,2],
                     float(gpu.qv[gpu.ids[j],2].mean()),float(abs(gpu.peaks[interior]).max())]
            if i%stride==0:
                frame=i//stride;nodes=gpu.qv.get()
                positions[frame]=nodes[:,[0,2,3,5]]
                stresses[frame]=gpu.stress[:,[0,1,2,4]].get()
                stretches[frame]=gpu.stretch.get()
                ever_cut|=nodes[:,2].min()<=0<=nodes[:,2].max()
                if first is None and nodes[:,2].min()<=0:first=float(t)
                if exited is None and nodes[:,2].max()<0:exited=float(t)
                if i in profile_index:
                    indices,weights=locate(nodes,ids,PROBE_X,probe_s)
                    out=cp.empty((len(indices),8),"d")
                    traces(((len(indices)+63)//64,),(64,),(gpu.ids,gpu.grad,gpu.qv,gpu.z,
                        cp.asarray(indices),cp.asarray(weights),out,np.int32(len(indices))))
                    prof[profile_index[i]]=out.get().reshape(len(PROBE_X),len(probe_s),8)
            if i%60==0 or i==len(times)-1:
                f.flush()
                progress=dict(n=n,step_hz=step_hz,t=float(t),wall_s=round(time.perf_counter()-tic,2))
                save_json(folder/"progress.json",progress)
                print(json.dumps(progress),flush=True)
        if not ever_cut or exited is None:raise ValueError("Trajectory did not completely cross")
        f.attrs.update(complete=True,first_contact_sample=first,first_all_exited_sample=exited)
    os.replace(partial,final)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=DEFAULT)
    parser.add_argument("--n",type=int,required=True)
    parser.add_argument("--step-hz",type=int,required=True)
    args=parser.parse_args()
    folder=args.output/f"n{args.n}_hz{args.step_hz}"
    with exclusive_output(folder):simulate(folder,args.n,args.step_hz)
