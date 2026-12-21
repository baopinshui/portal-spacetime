"""FP64 sample for storage tests, from the legacy nonlinear CUDA rim solver.

Run from the project root with offline-rim/.venv/Scripts/python.exe.
Generates tests/archive_trial/source.npy and source.json. This short experiment
contains no exterior and ends before the wave reaches the static solver boundary.
Use --replay-only in a fresh process to test restart from complete step 16.
"""
import argparse
import json
from pathlib import Path
import shutil
import numpy as np


def advance(host,dt,count):
    """Rebuild all coefficients and GPU buffers. Each yielded frame reuses host."""
    from portal_nr_3d import cp, L, D, fields, source
    assert host.dtype==np.float64 and host.shape[0]==20 and host.flags.c_contiguous
    ns,nt,nz=host.shape[1]-1,host.shape[2]-1,host.shape[3]
    x, y = np.linspace(-L,L,ns+1)[:,None], np.linspace(-L,L,nt+1)[None,:]
    n = (ns+1)*(nt+1)*nz
    ref = fields(x,y)
    stage = cp.RawKernel(source(list(ref),full=True),'stage')
    update = cp.RawKernel(r'''
extern "C" __global__ void update(int n, double a, double* __restrict__ u, const double* __restrict__ v) {
    int k=blockIdx.x*blockDim.x+threadIdx.x;
    if(k<n) u[k]+=a*v[k];
}''','update')
    stage.compile()
    update.compile()
    bg = cp.asarray(np.ascontiguousarray(np.stack(np.broadcast_arrays(*ref.values()))))
    U = cp.asarray(host)
    acc = cp.zeros_like(U)
    args = (np.int32(ns+1),np.int32(nt+1),np.int32(nz),np.float64(ns/np.pi),
            np.float64(nt/np.pi),np.float64(nz/(2*np.pi*D)),np.float64(dt))
    for _ in range(count):
        for a,c in ((0.,1/3),(-5/9,15/16),(-153/128,8/15)):
            stage(((nz+31)//32,(nt+2)//4,ns-1),(32,4),(*args,np.float64(a),bg,U,acc))
            update(((20*n+255)//256,),(256,),(np.int32(20*n),np.float64(c),U,acc))
        U.get(out=host)
        assert np.isfinite(host).all()
        yield host


def export(folder):
    from portal_nr_3d import L, D, initial_blocks, simulate, ij3
    ns, nt, nz = 64, 48, 64
    duration, steps, amp, mode = .15, 32, 5.e-5, 5
    shape = (steps+1, 20, ns+1, nt+1, nz)
    folder.mkdir(exist_ok=True, parents=True)
    out, info = folder/'source.npy', folder/'source.json'
    if out.exists() or info.exists():
        raise FileExistsError('Select an empty output directory with --folder')
    if shutil.disk_usage(folder).free < 8*np.prod(shape)+2**30:
        raise RuntimeError('Insufficient free disk for sample and 1 GiB reserve')
    x, y = np.linspace(-L,L,ns+1)[:,None], np.linspace(-L,L,nt+1)[None,:]
    host = np.empty(shape[1:])
    for a,c,u in initial_blocks(x,y,nz,amp,mode,True):
        host[:,:,:,a:c] = u
    dest = np.lib.format.open_memmap(out,mode='w+',dtype=np.float64,shape=shape)
    dest[0] = host
    for i,frame in enumerate(advance(host,duration/steps,steps),1):
        dest[i] = frame
    dest.flush()
    del dest
    # Independent call to the unmodified solver includes its causal margin check.
    end = simulate(ns,nt,nz,steps,amp,duration,True,mode,True)
    saved = np.load(out,mmap_mode='r')
    assert np.array_equal(saved[-1].view('u8'),end.view('u8'))
    meta = dict(shape=shape,dtype=saved.dtype.str,order='C',axes=['tau','component','x','y','z'],
                pairs=ij3,components=['delta_g','d_tau_delta_g'],h_m=.18/np.pi,D=D,
                origin=[0.,-L,-L,0.],spacing=[duration/steps,np.pi/ns,np.pi/nt,2*np.pi*D/nz],
                periodic=['z'],background='diag(-1,1,b*b,p*p); b=pi/2-cos(x); p=1+b*cos(y)/D',
                model='legacy four scalar, interior rim only',source='portal_nr_3d.py',
                mode=mode,amplitude=amp,shear=True,final_bitwise_match=True)
    info.write_text(json.dumps(meta,indent=2),encoding='utf-8')
    print(out,shape,out.stat().st_size,'bytes. Final state matches legacy solver bit for bit.')


def replay(folder,start=16):
    """Restart at a full RK step. Other saved frames only enter the comparator."""
    saved=np.load(folder/'source.npy',mmap_mode='r')
    meta=json.loads((folder/'source.json').read_text(encoding='utf-8'))
    assert list(saved.shape)==meta['shape'] and 0<=start<len(saved)-1
    host=np.array(saved[start],copy=True)
    compared=0
    for i,state in enumerate(advance(host,meta['spacing'][0],len(saved)-1-start),start+1):
        different=np.count_nonzero(state.view('u8')!=saved[i].view('u8'))
        if different:
            raise AssertionError(f'step {i}: {different} different FP64 words')
        compared+=state.size
    print(f'Restart at step {start}, states {start+1} to {len(saved)-1}: '
          f'{compared} FP64 words, 0 bit differences.')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,default=Path(__file__).resolve().parent/'archive_trial')
    parser.add_argument('--replay-only',action='store_true')
    args=parser.parse_args()
    if not args.replay_only:
        export(args.folder)
    replay(args.folder)
