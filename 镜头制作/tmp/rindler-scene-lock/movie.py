from shot import *
import csv
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
name='重力地面系_原棋盘场景_固定机位双门_无限制频移'
class Film(Shot):
 def __init__(self):
    super().__init__(3840)
    self.pose((-11.65,.45,9.25),7.,108.5,0)
    self.compute=self.ctx.compute_shader(glsl('resolve.comp'))
    self.final=self.ctx.texture((1920,1080),4,dtype='f1')
    self.final.bind_to_image(0,read=False,write=True)
    self.tiles=self.ctx.buffer(reserve=120*135*32)
    self.tiles.bind_to_storage_buffer(1)
    self.compute['rgb'].value=1;self.compute['dataTex'].value=2
    self.fbo.color_attachments[0].use(1);self.fbo.color_attachments[1].use(2)
 def frame(self,n):
    self.shoot(n/60-5)
    self.compute.run(120,135,1)
    self.ctx.memory_barrier()
    raw=self.final.read()
    data=np.frombuffer(self.tiles.read(),np.float32).reshape(-1,8)
    status,hops,err,hi=data.max(axis=0)[:4]
    lo=data[:,4].min()
    if status or err>1.e-3 or not np.isfinite(data).all() or lo<=0:
        d=self.report()
        bad=np.argwhere((d[:,:,0]>0)|(d[:,:,2]>.001))
        print('audit',n,bad[:5],d[tuple(bad[0])] if len(bad) else 'nonfinite')
        raise RuntimeError([n,status,hops,err,lo,hi])
    return raw,[n,n/60-5,int(status),int(hops),float(err),float(lo),float(hi)]
def run():
    s=Film()
    args=[str(ff),'-nostdin','-loglevel','error','-n','-f','rawvideo','-pix_fmt','rgba','-s','1920x1080','-r','60','-i','pipe:0','-an','-filter_threads','1','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1','-c:v','libx264','-threads','6','-crf','13','-preset','fast','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart',str(here/(name+'.mp4'))]
    with sp.Popen(args,stdin=sp.PIPE,bufsize=2**22) as enc, (here/'rays.csv').open('w',newline='') as data:
        log=csv.writer(data)
        log.writerow(['frame','T_ground','status','max_mouth_entries','max_relative_energy_residual','min_D','max_D'])
        for n in range(1201):
            raw,meta=s.frame(n)
            if n in (0,300,450,599,720,1200):
                Image.frombytes('RGBA',(1920,1080),raw).convert('RGB').save(here/('frame%04d.png'%n))
            log.writerow(meta)
            if n%60==0:print(meta,flush=True);data.flush()
            if n<1200:enc.stdin.write(raw)
        enc.stdin.close()
        if enc.wait()!=0: raise RuntimeError("encoding failed")
    print('Finished',flush=True)
if __name__=='__main__':run()

