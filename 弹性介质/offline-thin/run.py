"""Three-dimensional sharp-interface finite element runs for the two soft cubes."""
import argparse
import ctypes as ct
import itertools
import json
import math
import os
from pathlib import Path
import time

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import h5py
import numpy as np
from storage import exclusive_output,save_json

HERE = Path(__file__).resolve().parent
F64 = np.ctypeslib.ndpointer(dtype=np.float64,flags="C_CONTIGUOUS")
I32 = np.ctypeslib.ndpointer(dtype=np.int32,flags="C_CONTIGUOUS")


def library():
    dll = ct.CDLL(str(HERE/"thin.dll"))
    dll.create.argtypes = [ct.c_int,ct.c_int,I32,F64,F64,F64,ct.c_double,ct.c_double,ct.c_double,ct.c_int]
    dll.create.restype = ct.c_void_p
    dll.destroy.argtypes = [ct.c_void_p]
    dll.steps.argtypes = [ct.c_void_p,ct.c_double,ct.c_int]
    dll.snapshot.argtypes = [ct.c_void_p,F64,F64]
    dll.diagnose.argtypes = [ct.c_void_p,F64]
    dll.clipping.argtypes = [F64,F64]
    return dll


def mesh(n):
    indices=np.indices((n+1,)*3).reshape(3,-1).T
    ref=.88*(indices/n-.5)
    cells=[]
    for origin in itertools.product(range(n),repeat=3):
        for perm in itertools.permutations(range(3)):
            corners=np.zeros((4,3),int)
            for k,axis in enumerate(perm):
                corners[k+1: ,axis]=1
            local=np.where(np.asarray(origin)%2,1-corners,corners)
            cells.append(np.ravel_multi_index((local+origin).T,(n+1,)*3))
    cells=np.array(cells,np.int32)
    edges=ref[cells[:,1:]]-ref[cells[:,:1]]
    g=np.linalg.inv(edges).transpose(0,2,1)
    grad=np.ascontiguousarray(np.concatenate([-g.sum(axis=1,keepdims=True),g],axis=1))
    return ref,cells,grad


def initial(ref,t,eps,speed=.4,radius=3.):
    gamma=1/np.sqrt(1-eps*speed**2)
    omega=speed/radius
    angle=gamma*omega*t
    s,c=np.sin(angle),np.cos(angle)
    x=c*(radius+ref[:,0])-s*ref[:,2]-radius
    z=(-s*(radius+ref[:,0])-c*ref[:,2])/gamma
    q=np.column_stack([x,ref[:,1],z])
    v=np.column_stack([gamma**2*omega*z,np.zeros_like(x),-omega*(radius+x)])
    return q,v


def stresses(qv,z,cells,grad,eps,rho,speed=.4,radius=3.):
    nodal=qv[cells]
    q,v=nodal.mean(axis=1).reshape(-1,2,3).transpose(1,0,2)
    F=nodal[:,:,:3].transpose(0,2,1)@grad
    active=q[:,2]>0
    w=-speed/(radius*(1-eps*speed**2))*active
    a=speed*w
    vel=v+np.column_stack([w*q[:,2],np.zeros(len(q)),-w*q[:,0]])
    lapse=1+eps*a*q[:,0]
    relative_speed=np.linalg.norm(vel,axis=1)/lapse
    l2=lapse*lapse-eps*np.sum(vel*vel,axis=1)
    cov=(F.transpose(0,2,1)@vel[:,:,None])
    C=F.transpose(0,2,1)@F+(eps/l2)[:,None,None]*(cov@cov.transpose(0,2,1))
    eig,axes=np.linalg.eigh(C)
    stretch=np.sqrt(eig)
    root=(axes*stretch[:,None,:])@axes.transpose(0,2,1)
    J=stretch.prod(axis=1)
    Z=z[:,:,:9].mean(axis=1).reshape(-1,3,3)
    Jz=np.sqrt(np.linalg.det(Z))
    eye=np.eye(3)
    M=.18*eye+.10*Jz[:,None,None]*np.linalg.inv(Z)
    T=np.einsum("eij,eji->e",M,C)/J
    k=.5*((.18+.10/Jz)*J-T)
    sigma=rho*((root@M@root)/(J*J)[:,None,None]+(k/J)[:,None,None]*eye)
    principal=np.linalg.eigvalsh(sigma)
    return sigma,stretch,principal,relative_speed


def run(case,folder,n,substeps,threads,end,hz=60,start_time=-6.,speed=.4,radius=3.,offset=0.,backend="cpu"):
    folder.mkdir(parents=True,exist_ok=True)
    eps=1. if case=="rel" else 1/299792458.**2
    rho=1. if case=="rel" else 1000.
    if n<1 or hz<1 or substeps<1 or threads<1 or not (0<speed and eps*speed**2<1 and radius>0 and end>start_time):
        raise ValueError("Invalid mesh, time range or circular motion")
    gamma=1/np.sqrt(1-eps*speed**2)
    incident_kinetic=gamma**2*speed**2/(gamma+1)
    ref,cells,grad=mesh(n)
    placement=ref+[offset,0,0]
    if backend not in ("cpu","cuda"):
        raise ValueError(f"Unknown FEM backend {backend}")
    dll=library() if backend=="cpu" else None
    q,v=initial(placement,start_time,eps,speed,radius)
    if q[:,2].min()<=0:
        raise ValueError("Initial cube must lie entirely in the entrance exterior")
    nv,ne=len(ref),len(cells)
    qv=np.column_stack((q,v))
    z=np.empty((ne,4,10))
    z[:,:,:9]=np.eye(3).ravel()
    z[:,:,9]=0
    info=np.empty(2)
    config=dict(case=case,n=n,start=start_time,end=end,Hz=hz,dt=1/(hz*substeps),
                elements=ne,thickness_m=0,aperture_radius_m=2,axis_distance_m=radius,
                mouth_speed_m_s=speed,cube_width_m=.88,center_offset_m=offset,fracture=False,
                mu_specific=.18,maxwell_shear_modulus_specific=.10,relax_s=.4,
                specific_stress=(case=="rel"),reference_density_SI=None if case=="rel" else rho,
                c_m_s=1/np.sqrt(eps),method="affine tetrahedra, exact volume cut and shape derivative, SSPRK3",
                stress_basis="material polar rest axes, xx yy zz xy xz yz, centroid on its actual side")
    ts=np.arange(round((end-start_time)*hz)+1)/hz+start_time
    unit="Pa" if case=="soft" else "m2_s2"
    b=None
    gpu=None
    integrating=False
    start=time.perf_counter()
    E0=None
    relative_energy=0.
    rim=2.
    max_speed=0.
    biggest=-1
    min_s=1.
    max_s=1.
    exit_time=None
    peak={}
    partial=folder/"simulation.partial.h5"
    if (folder/"simulation.h5").exists():
        raise FileExistsError(folder/"simulation.h5")
    try:
        resume=partial.exists()
        with h5py.File(partial,"r+" if resume else "x") as f:
            if resume:
                if json.loads(f.attrs["config_json"])!=config:
                    raise ValueError("Existing partial trajectory has different physical or sampling parameters")
            else:
                f.attrs["config_json"]=json.dumps(config)
                for name,val in dict(t=ts,reference=ref,tetrahedra=cells,shape_gradients=grad).items():
                    f.create_dataset(name,data=val)
            save_json(folder/"config.json",config)
            def series(name,shape):
                if resume:return f[name]
                return f.create_dataset(name,(len(ts),*shape),dtype="f8",chunks=(1,*shape),compression="lzf",shuffle=True)
            positions=series("q_v",(nv,6))
            stress_ds=series("stress_"+unit,(ne,6))
            stretch_ds=series("principal_stretches",(ne,3))
            energy_ds=f.require_dataset("canonical_energy_specific",(len(ts),),dtype="f8")
            cp=f.require_group("checkpoints")
            begin=0
            if resume and "last_checkpoint" in f.attrs:
                saved=int(f.attrs["last_checkpoint"])
                meta=json.loads(cp[str(saved)].attrs["restart_json"])
                E0,relative_energy,rim,max_speed,biggest,min_s,max_s,exit_time,peak=meta["diagnostics"]
                qv[:]=positions[saved]
                z[:]=cp[str(saved)]
                integrating=meta["integrating"]
                if integrating and backend=="cpu":
                    b=dll.create(nv,ne,cells,grad,np.ascontiguousarray(qv[:,:3]),np.ascontiguousarray(qv[:,3:]),eps,speed,radius,threads)
                    dll.restore_internal.argtypes=[ct.c_void_p,F64]
                    dll.restore_internal(b,z)
                begin=saved+1
            if backend=="cuda":
                from cuda_backend import CudaBody
                gpu=CudaBody(cells,grad,qv,z,eps,speed,radius)
            history=json.loads(f.attrs.get("backend_history","[]"))
            if begin and not history:
                history=[dict(first_frame=0,backend="cpu")]
            history=[entry for entry in history if entry["first_frame"]<begin]
            if begin<len(ts) and (not history or history[-1]["backend"]!=backend):
                history.append(dict(first_frame=begin,backend=backend))
            f.attrs["backend_history"]=json.dumps(history)
            device=gpu.device_name if gpu is not None else "CPU"
            print(json.dumps(dict(backend=backend,device=device,
                                  next_frame=begin,checkpoint_tau=float(ts[begin-1]) if begin else None)),flush=True)
            last_report=start
            for i in range(begin,len(ts)):
                t=ts[i]
                if not integrating:
                    q,v=initial(placement,t,eps,speed,radius)
                    if q[:,2].min()<=0:
                        q,v=initial(placement,ts[i-1],eps,speed,radius)
                        integrating=True
                        if gpu is None:
                            b=dll.create(nv,ne,cells,grad,q,v,eps,speed,radius,threads)
                    qv[:,:3],qv[:,3:]=q,v
                    if gpu is not None:gpu.qv.set(qv)
                if integrating:
                    if gpu is not None:
                        gpu.steps(1/(hz*substeps),substeps)
                        info[:]=gpu.diagnose()
                        gpu.qv.get(out=qv)
                    else:
                        done=dll.steps(b,1/(hz*substeps),substeps)
                        if done!=substeps or not dll.diagnose(b,info):
                            raise RuntimeError(f"Inadmissible FEM state in frame {i} at tau={t}, substep {done}")
                        dll.snapshot(b,qv,z)
                else:
                    # Evaluate the discrete energy once on the exact exterior
                    # solution, which then conserves it up to first contact.
                    if E0 is None and gpu is not None:
                        info[:]=gpu.diagnose()
                    elif E0 is None:
                        probe=dll.create(nv,ne,cells,grad,q,v,eps,speed,radius,threads)
                        try:
                            if not dll.diagnose(probe,info):
                                raise RuntimeError("Initial material state")
                        finally:
                            dll.destroy(probe)
                    if E0 is not None:info[:]=[E0,2]
                if E0 is None:E0=float(info[0])
                if gpu is not None:
                    components,stretches,frame_speed,j,signed_peak=gpu.output_fields(rho)
                else:
                    sigma,stretches,principal,speeds=stresses(qv,z,cells,grad,eps,rho,speed,radius)
                    components=sigma[:,[0,1,2,0,0,1],[0,1,2,1,2,2]]
                    frame_speed=float(speeds.max())
                    j,k=np.unravel_index(np.argmax(abs(principal)),principal.shape)
                    signed_peak=float(principal[j,k])
                positions[i]=qv
                stress_ds[i]=components
                stretch_ds[i]=stretches
                energy_ds[i]=info[0]
                relative_energy=max(relative_energy,abs(info[0]-E0)/incident_kinetic)
                rim=min(rim,float(info[1]))
                max_speed=max(max_speed,frame_speed)
                min_s=min(min_s,float(stretches.min()))
                max_s=max(max_s,float(stretches.max()))
                if abs(signed_peak)>biggest:
                    biggest=abs(signed_peak)
                    peak=dict(t=float(t),element=int(j),signed_stress=signed_peak,material_xyz=ref[cells[j]].mean(axis=0).tolist())
                if exit_time is None and qv[:,2].max()<0:exit_time=float(t)
                if i%(2*hz)==0 or i==len(ts)-1:
                    if gpu is not None and integrating:gpu.z.get(out=z)
                    if str(i) in cp:cp[str(i)][:]=z
                    else:cp.create_dataset(str(i),data=z,compression="lzf",shuffle=True)
                    cp[str(i)].attrs["restart_json"]=json.dumps(dict(integrating=integrating,diagnostics=[
                        E0,relative_energy,rim,max_speed,biggest,min_s,max_s,exit_time,peak]))
                    f.flush()
                    f.attrs["last_checkpoint"]=i
                whole_second=i%hz==0 or i==len(ts)-1
                if whole_second:
                    f.attrs["last_frame"]=i
                    f.flush()
                now=time.perf_counter()
                if whole_second or i==begin or now-last_report>=10:
                    prog=dict(case=case,n=n,backend=backend,device=device,frame=i,tau=float(t),end=end,wall_seconds=round(now-start,2),
                              peak_abs_stress=biggest,max_energy_error_relative_to_incident_kinetic=relative_energy)
                    save_json(folder/"progress.json",prog)
                    last_report=now
                    if whole_second or i==begin:print(json.dumps(prog),flush=True)
            final_fraction=float(np.mean(np.all(qv[cells,2]<0,axis=1)))
            summary=dict(complete=True,case=case,n=n,frames=len(ts),end=end,
                         first_all_nodes_exited=exit_time,fully_exited_tetrahedra_fraction=final_fraction,
                         peak_abs_principal_stress=biggest,stress_unit=unit,peak_location=peak,
                         principal_stretch_range=[min_s,max_s],max_local_speed_m_s=max_speed,
                         rim_clearance_m=rim,max_energy_error_relative_to_incident_kinetic=relative_energy,
                         exit_mean_velocity=qv[cells,3:].mean(axis=(0,1)).tolist())
            if not np.isfinite(biggest) or (end>=6 and final_fraction!=1):
                raise RuntimeError(f"Run incomplete: {summary}")
            f.attrs["summary_json"]=json.dumps(summary)
            f.attrs["complete"]=True
        os.replace(partial,folder/"simulation.h5")
        save_json(folder/"summary.json",summary)
    finally:
        if b is not None:dll.destroy(b)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("case",choices=["rel","soft"])
    p.add_argument("output",type=Path)
    p.add_argument("--n",type=int,default=8)
    p.add_argument("--substeps",type=int,default=2)
    p.add_argument("--hz",type=int,default=60)
    p.add_argument("--threads",type=int,default=4)
    p.add_argument("--end",type=float,default=48)
    p.add_argument("--start",type=float,default=-6)
    p.add_argument("--speed",type=float,default=.4)
    p.add_argument("--radius",type=float,default=3.)
    p.add_argument("--offset",type=float,default=0.)
    p.add_argument("--backend",choices=["cpu","cuda"],default="cpu")
    a=p.parse_args()
    with exclusive_output(a.output):
        run(a.case,a.output,a.n,a.substeps,a.threads,a.end,hz=a.hz,start_time=a.start,speed=a.speed,radius=a.radius,offset=a.offset,backend=a.backend)
