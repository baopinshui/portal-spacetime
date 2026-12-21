from shotcut import *
def render():
    t=time.monotonic()
    cam=Camera(2)
    print(cam.ctx.info['GL_RENDERER'],flush=True)
    rgb,stats=cam.frame(69)
    prev=np.fromfile(raw/'69.rgb',np.uint8).reshape(rgb.shape)
    print('handoff',cv2.absdiff(rgb,prev).mean(),flush=True)
    for k in [335,336,337,338,490,506,526,607]+list(range(70,608)):
        if (raw/f'{k}.rgb').exists():continue
        count=4 if k<130 else 2 if k<230 else 1
        if count>1:
            imgs,stats=zip(*[cam.frame(k+.48*((j+.5)/count-.5)) for j in range(count)])
            def avg(a,b):return cv2.addWeighted(a,.5,b,.5,0.)
            rgb=avg(*imgs) if count==2 else avg(avg(*imgs[:2]),avg(*imgs[2:]))
            stats=np.max(stats,axis=0)
        else:rgb,stats=cam.frame(k)
        cache(k,rgb,stats)
        if k%20==0 or k>605 or 335<=k<=338:print(k,time.monotonic()-t,stats,flush=True)
if __name__=='__main__':render()
