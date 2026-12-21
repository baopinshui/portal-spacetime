from commit import *
folder=wd/'tracking'
folder.mkdir(exist_ok=True)
edits=[[l,r,n,n.replace('.mp4','_锁定光点.mp4')] for l,r,n,_,_ in rows[3:5]]
frames=[604,605,649,680,842,845,846,873,879,880,894,898,899,905,908,909,914,915,919,920,921,922,927,928,938,956,967,984,992,1036,1134,1135]
def check_motion():
    for k in range(649,end):
        p,c,z=view(k)
        assert z==2.16 and np.array_equal(c,xy(*p[1:3]))
        assert c[1]-540/z>-71
    for k in range(end,end+7):
        assert np.array_equal(view(k)[1],view(end-1)[1]) and view(k)[2]==2.16
    assert all(view(k)[2]>view(k+1)[2] for k in range(end+6,992))
    print('Locked',end-649,'frames, last anchor',view(end)[1],flush=True)
def render_new():
    check_motion()
    for a,b,n,m in edits:
        dst=folder/m
        if not dst.exists():
            with encoder(dst,b-a,crf=13) as f:
                for k in range(a-edge,b-edge):
                    im=background_frame(k)
                    if k in frames:im.resize((480,270),Image.Resampling.LANCZOS).save(folder/f'ref{k}.png')
                    if 649<=k<end:assert im.getpixel((1440,540))==(255,201,26)
                    f.write(im.tobytes())
                    if k%50==0:print(k,flush=True)
        proof(dst,b-a,(1920,1080))
if __name__=='__main__':render_new()
