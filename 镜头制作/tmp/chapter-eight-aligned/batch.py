from pathlib import Path
import sys,time,csv
work=Path(__file__).resolve().parent
drop=work.parent/'chapter-eight-ground-drop'
sys.path.insert(0,str(drop))
from render import Renderer,camera,width,count,np,cv2,shot,source
import orbit
from PIL import Image
target=work/'rays'
target.mkdir(exist_ok=True)
def resolve(cam):
    # Reduce the four original samples and gather all subpixel diagnostics on device.
    src=(work.parent/'rindler-scene-lock/resolve.comp').read_text()
    src=src.replace('ivec2 p=','ivec2 p=').replace('void main(){','uniform int cols;\nvoid main(){')
    src=src.replace('vec4 d=texelFetch(dataTex,coord,0);','''vec4 d=texelFetch(dataTex,coord,0);
   if(p.x>=cols)d=vec4(0.,0.,0.,1.);
   if(any(isnan(d))||any(isinf(d)))d.x=5.;''')
    prog=cam.ctx.compute_shader(src)
    out=cam.ctx.texture((1920,1080),4,dtype='f1')
    out.bind_to_image(0,read=False,write=True)
    stats=cam.ctx.buffer(reserve=120*135*32)
    stats.bind_to_storage_buffer(1)
    prog['rgb'].value=3;prog['dataTex'].value=4
    for i,tex in enumerate(cam.fbo.color_attachments):
        if i<2:tex.use(3+i)
    cam.mat.use(0)
    def get(cols):
        prog['cols'].value=cols
        blocks=(cols+15)//16
        prog.run(blocks,135,1);cam.ctx.memory_barrier()
        res=np.frombuffer(stats.read(),np.float32).reshape(135,120,8)[:,:blocks,:5]
        invalid,b,err,hi,unused=res.max(axis=(0,1))
        lo=res[:,:,4].min()
        assert not invalid and err<.001 and lo>0 and np.isfinite(res).all(),(cols,invalid,err,lo)
        rgb=np.frombuffer(out.read(),np.uint8).reshape(1080,1920,4)[:,:cols]
        return cv2.cvtColor(rgb,cv2.COLOR_RGBA2RGB),[int(b),float(err),float(lo),float(hi)]
    return get
def draw(cam,fetch,k):
    if k<0:
        t=k/60;eye=orbit.pose(k+664);pitch=1.65;fov=103.;n=1920
    else:
        t,eye,pitch,fov=camera(k);n=width(k)
    cam.pose(eye,pitch,fov)
    cam.ctx.viewport=(0,0,n*2,2160)
    cam.p['uResolution'].value=(n*2,2160)
    cam.shoot(t)
    return fetch(n)
def stage(early):
    if early:
        shot.source=orbit.source
        cam=orbit.Camera(960)
        for k in range(-664,-102):
            p=target/f'{k}.rgb'
            if not p.exists():
                img,err=cam.draw(k+664)
                yield k,img,[0,err,1,1]
        cam=orbit.Camera(3840)
        frames=range(-102,0)
    else:
        shot.source=source
        cam=Renderer(2)
        frames=range(count)
    fetch=resolve(cam)
    for k in frames:
        p=target/f'{k}.rgb'
        if p.exists():continue
        img,report=draw(cam,fetch,k)
        if k in (0,234,437,452,466,490,910,1047,1275,1594):
            ref,orig=cam.picture(k)
            assert cv2.absdiff(img,ref).max()<=1 and np.allclose(orig,report),(k,report,orig)
        yield k,img,report
if __name__=='__main__':
    timer=time.monotonic()
    early='--early' in sys.argv
    with (work/('orbit.csv' if early else 'fall.csv')).open('a',newline='') as data:
        log=csv.writer(data)
        for k,img,report in stage(early):
            img.tofile(target/f'{k}.part')
            (target/f'{k}.part').rename(target/f'{k}.rgb')
            log.writerow([k,*report])
            if k%40==0 or k in (-1,1594,-664):
                print(k,round(time.monotonic()-timer,2),report,flush=True)
                data.flush()
