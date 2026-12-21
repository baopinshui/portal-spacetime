from render72 import *
w=372
h=360
for k in [len(PLAN)-1,0]:
    xy=spatial_axes(k)
    a=loadk(k,check=True)
    coeff=np.array([1,0,0,0],np.float32)
    for eye in [2,0]:
        print(eye,filmcam(a,a,xy,eye,coeff,light=eye==2,w=w,h=h)[1])
    g=blendcpu(a,a,coeff,8)
    grid=cp.asarray(g),*[cp.asarray(v,dtype=cp.float32) for v in xy]
    for lim,step in [(8.55,.025),(8.55,.0125)] if k else [(8.55,.025)]:
        lib=source(limit=lim,maxsteps=16000 if step==.025 else 32000)
        fn=lib.get_function('trace')
        raw=rv.run(grid,fn,w,h,0,step,cam=filmcam(a,a,xy,0,coeff,w=w,h=h)[0])
        rv.image(LOG/f's{k}_{lim}_{step}.png',raw)
        if lim==8.55 and step==.025:ref=raw
        else:
            err=np.abs(raw.astype(float)-ref)[:,:,:3].max(axis=2)
            print('diff',np.mean(err),np.percentile(err,[50,90,99,99.9,100]),np.mean(err>16),abs(raw[:,:,:3].astype(float)-ref[:,:,:3]).mean())
    del grid,a,g
    cp.get_default_memory_pool().free_all_blocks()
lib=source(static=True)
rv.image(LOG/'n0.png',rv.run(None,lib.get_function('trace'),w,h,2,.028))
