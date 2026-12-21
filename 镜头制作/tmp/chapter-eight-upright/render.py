from shotcut import *
def render():
    t=time.monotonic()
    cam=Camera(2)
    print(cam.ctx.info['GL_RENDERER'],flush=True)
    import shutil
    old=work.parent/'chapter-eight-clean-cut'/'raw'
    if not (raw/'stats.csv').exists():
        for k in range(131):shutil.copyfile(old/f'{k}.rgb',raw/f'{k}.rgb')
        (raw/'stats.csv').write_text(''.join(line for line in (old/'stats.csv').read_text().splitlines(True) if int(line.split(',')[0])<131))
    for k in range(131,608):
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
