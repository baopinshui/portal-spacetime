"""Dense synthetic capacity and reconstruction tests for the Hermite archive.

These are kinematic stress inputs, not Einstein solutions or null-ray tests.
Run with Python in the project root. Only the small JSON report is retained.
"""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from portal_archive import Shard, cut, write


ROOT=Path(__file__).resolve().parent/'archive_trial'
SHAPE=(32,24,32)
STEPS=32
NC=10
DX=.0234375
DT=.0046875
TOL=(1e-8,1e-7,1e-6)
SIDE=(12,12,16)
SEED=45321
DIRECTIONS=np.array([[1,2,-1],[-2,1,3],[3,-1,1],[-1,-3,-1]],float)
DIRECTIONS/=np.linalg.norm(DIRECTIONS,axis=1)[:,None]
# (wavelengths measured in cells, amplitude of each mode)
CASES={
    'long':([256,192,128,160],[1.e-3]*4),
    'moderate':([64,48,40,56],[1.e-3]*4),
    'short_strong':([16,12,10,14],[1.e-2]*4),
    'weak_ripple':([128,5.25,4,3.5],[1.e-3,1.e-5,1.e-5,1.e-5]),
}


def dense(lengths,amplitudes):
    arr=np.zeros((STEPS+1,2*NC,*SHAPE),np.float64)
    phases=np.random.default_rng(SEED).uniform(0,2*np.pi,(len(lengths),NC))
    coords=np.ogrid[tuple(slice(0,n) for n in SHAPE)]
    for length,amp,direction,phi in zip(lengths,amplitudes,DIRECTIONS,phases):
        k=2*np.pi/(length*DX)
        phase=k*DX*sum(u*x for u,x in zip(direction,coords))+phi[:,None,None,None]
        for j in range(STEPS+1):
            angle=phase-k*(j*DT)
            arr[j,:NC]+=amp*np.sin(angle)
            arr[j,NC:]-=amp*k*np.cos(angle)
    assert np.all(np.max(abs(arr[:,:NC]),axis=1)>0)
    return arr


def pulse():
    # A compact travelling bump. At x=16 the field and slope vanish at
    # steps 0, 16 and 32, while the order-1e-4 peak occurs at step 8.
    x=(np.arange(SHAPE[0])-16)*DX
    width=1.35*DX
    u=(x[None,:]-(np.arange(STEPS+1)[:,None]-8)*DT)/width
    f=np.maximum(1-u*u,0)
    amps=1.e-4*np.linspace(1,.55,NC)[None,:,None]
    arr=np.empty((STEPS+1,2*NC,*SHAPE),np.float64)
    arr[:,:NC]=(amps*(f[:,None,:]**6))[:,:,:,None,None]
    arr[:,NC:]=(amps*(12*u*f**5/width)[:,None,:])[:,:,:,None,None]
    assert np.all(arr[::16,:,16]==0) and arr[8,0,16,0,0]==1.e-4
    return arr


def test(arr,e,path,packet=False):
    info=dict(spacing=[DT,DX,DX,DX],synthetic=True,
              axes=['time','component','x','y','z'])
    ed=100*e
    result=write(path,arr,info,e=e,ed=ed,side=SIDE,level=2)
    count=0
    peak=np.zeros(2)
    sums=np.zeros(2)
    with Shard(path) as sh:
        for loc in sh.index:
            block=sh.read(loc)
            delta=block-arr[cut(loc,sh.side)]
            pairs=delta.reshape(STEPS+1,2,-1)
            count+=pairs.size
            peak=np.maximum(peak,np.max(abs(pairs),axis=(0,2)))
            sums+=np.sum(pairs**2,axis=(0,2))
        if packet:
            x=16
            start=x//sh.side[0]*sh.side[0]
            trace=sh.read((start,0,0))[:,0,x-start,0,0]
            assert np.argmax(abs(trace))==8 and abs(trace[8]-1.e-4)<=e
            result.update(recovered_peak=float(trace[8]),peak_step=int(np.argmax(trace)),
                          naive_keep_every_16_steps_peak=0.)
    assert count==arr.size and np.all(peak<=[e,ed])
    result.update(e_g=e,e_t=ed,max_g=float(peak[0]),max_dt=float(peak[1]),
                  rms_g=float(np.sqrt(2*sums[0]/count)),rms_dt=float(np.sqrt(2*sums[1]/count)),
                  raw_to_file=arr.nbytes/result['bytes'],
                  internal_kept_fraction=result['midpoints']/((STEPS-1)*NC*np.prod(SHAPE).item()))
    return result


def main():
    ROOT.mkdir(exist_ok=True)
    results={}
    with TemporaryDirectory(dir=ROOT,prefix='wave-test-') as tmp:
        for case in [*CASES,'pulse']:
            arr=pulse() if case=='pulse' else dense(*CASES[case])
            results[case]=[]
            for e in TOL:
                path=Path(tmp)/'wave.g4h'
                result=test(arr,e,path,case=='pulse')
                path.unlink()
                results[case].append(result)
                print(case,e,result['codec'],'bytes/point-step %.5f'%result['bpp'],
                      'max %.5g %.5g'%(result['max_g'],result['max_dt']),
                      'kept %.3f'%result['internal_kept_fraction'],flush=True)
            del arr
    report=dict(kind='Synthetic plane-wave stress tests only, not numerical relativity data',
        shape=SHAPE,steps=STEPS,frames=STEPS+1,dx=DX,dt=DT,components=NC,
        mode='sin(k*n.x-k*t+phase) at speed 1 plus exact analytic time derivative',
        phases='numpy default_rng(seed).uniform(0,2*pi,(4,10))',seed=SEED,
        unit_directions=DIRECTIONS.tolist(),cases_wavelength_cells_and_amplitudes=CASES,
        pulse='Compact travelling (1-u^2)^6 bump, half-width 1.35 dx, centred at x=16 dx at step 8',
        tol='absolute pointwise e_t=100*e_g, all nodes and all frames checked',
        side=SIDE,level=2,
        bpp='Total shard bytes including both endpoints, all 20 channels and index, per site per time step',
        results=results)
    (ROOT/'stress.json').write_text(json.dumps(report,indent=2),encoding='utf-8')


if __name__=='__main__':
    main()
