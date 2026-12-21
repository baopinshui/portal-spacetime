from check import *
from scene import ease
from pathlib import Path
import re
sources={}
for line in (here/'scan-result.txt').read_text('utf-8-sig').splitlines():
 if line.startswith(('V1,','V2,')):
    tr,title,a,b,ip,op,disable,path,_=line.split(',')
    if int(a) in [129515,129865,130202,131578,132494]:
        assert Path(path).name==title and int(ip)==0 and int(op)==int(b)-int(a) and disable=='false'
        sources[int(a),int(tr[1])-1]=(int(b),Path(path))
def row(f):
    k=f-129515
    if 0<=k<687:
        # The red A_mu is below the equation, at x=220 and y=395..469.
        return round(165+(200*ease(k,75,109)+118*ease(k,450,501))*(1-ease(k,656,708)))
    if 687<=k<1125:
        return round(165+318*(1-ease(k,656,708))+299*ease(k,738,778)*(1-ease(k,1060,1119)))
    k=f-131578
    return round(165+(133+158*ease(k,80,145))*ease(k,34,69)*(1-ease(k,442,480)))
def jobs():
    for (a,j),(b,src) in sources.items():
        if a==132494:
            yield a,b,j,src,[v1,v2][j]
        elif j==1:
            yield a,b,j,src,src.with_name(src.stem+'_随虚化下移.mov')
def shift(a,b,j,src,dst):
    assert j==1
    if dst.exists():return
    w,h=320,316
    args=[ff,'-v','error','-xerror','-i',src,'-vf','format=argb,crop=320:316:13:165','-f','rawvideo','-']
    tmp=here/f'panel-{a}.mov'
    cmd=[ff,'-v','error','-xerror','-y','-f','rawvideo','-pixel_format','argb','-video_size','320x820','-framerate','60','-i','pipe:0','-an','-vf','pad=1920:1080:13:0:color=black@0,setsar=1','-c:v','qtrle','-g','1','-pix_fmt','argb','-threads','1','-video_track_timescale','60000','-movflags','+faststart',tmp]
    with sp.Popen(args,stdout=sp.PIPE) as srcpipe,sp.Popen(cmd,stdin=sp.PIPE) as target:
        for f in range(a,b):
            y=row(f)
            pix=srcpipe.stdout.read(w*h*4)
            assert len(pix)==w*h*4 and 165<=y<=490
            target.stdin.write(bytes(y*w*4)+pix+bytes((820-y-h)*w*4))
        target.stdin.close()
        assert not srcpipe.stdout.read() and srcpipe.wait()==0 and target.wait()==0
    verify(tmp,b-a,True)
    tmp.rename(dst)
if __name__=='__main__':
    for job in sorted(jobs()):
        print(job[0],job[-1].name,flush=True)
        if job[0]!=132494:shift(*job)
