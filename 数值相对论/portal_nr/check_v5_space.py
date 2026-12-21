"""End-of-run spatial renderer: compare the output with half the step size."""
import json,zlib
import numpy as np
from render_film import PLAN, W,H,rv,cp,loadk,axes,filmcam,fname


def check():
    k=len(PLAN)-1
    a=loadk(k)
    xy=axes(k)
    cam=filmcam(a,a,xy,0,np.array([0,0,1,0],np.float32))
    # Same component ordering and camera as blend at the final knot.
    field=np.zeros((128,*a.shape[:2],8),np.float32)
    field[...,:6]=a[...,4:10].transpose(2,0,1,3)
    grid=cp.asarray(field),*[cp.asarray(x,dtype=cp.float32) for x in xy]
    del field,a
    raw=zlib.decompress(fname('space',359).read_bytes())
    base=np.frombuffer(raw,np.uint8).reshape(H,W,3).astype(np.int16)
    report={'step':PLAN[k]['step'],'width':W,'height':H,'runs':[]}
    for scale in (1,2):
        length=.038/scale
        budget=7200*scale
        mod=rv.source(False,3,budget)
        pixels=rv.run(grid,mod.get_function('trace'),W,H,0,length,diags=True,cam=cam)
        status=pixels[...,3]
        if status.max()>1:raise ValueError('ray integration error')
        delta=np.abs(base-pixels[...,:3])
        report['runs'].append(dict(step=length,budget=budget,
            unfinished=int(np.count_nonzero(status)),mean_abs_rgb=float(delta.mean()),
            unequal_pixels=int(np.count_nonzero(delta.max(axis=2))),
            fraction_pixels_max_channel_diff_gt_16=float((delta.max(axis=2)>16).mean()),
            abs_rgb_percentiles_50_95_99_999=np.percentile(delta,[50,95,99,99.9]).tolist()))
    print(report)
    (rv.HERE/'logs'/'full_04'/'space_check.json').write_text(json.dumps(report,indent=2))


if __name__=='__main__':
    check()
