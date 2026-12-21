from pathlib import Path
import os,sys,subprocess as sp
import numpy as np, cv2
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'chapter-seven-red-wave'))
from production import ff,probe,root
media=root/'剪辑/视频'
source=root/'剪辑/分镜/无限下落/optozorax_引力演示_0035至0053.mp4'
prev=media/'第七节_无限下落_引力演示小窗.mov'
old=media/'第七节_引力演示小窗退场.mov'
new=media/'第八节_引力演示小窗_连续退场.mov'
count=46
start=90+279
join=124275
roi=np.s_[107:973,190:1730,:3]
def decode(path,k,n,raw=False):
    filt=['-vf','scale=1540:866:flags=lanczos:in_color_matrix=bt709:in_range=tv:out_range=pc'] if raw else []
    shape=(866,1540,3) if raw else (1080,1920,4)
    args=[ff,'-v','error','-ss',str(k/60),'-i',path,'-frames:v',str(n),*filt,'-an','-pix_fmt','rgb24' if raw else 'rgba','-f','rawvideo','pipe:1']
    with sp.Popen(args,stdout=sp.PIPE) as p:
        for j in range(n):
            yield np.frombuffer(p.stdout.read(int(np.prod(shape))),np.uint8).reshape(shape)
        assert p.wait()==0
def read(tag,f):
    return cv2.imdecode(np.fromfile(here/f'{tag}-{f}.png',np.uint8),1)
def sheet(tag,frames,out,cols=2):
    def small(f):
        im=cv2.resize(read(tag,f),(512,288),interpolation=cv2.INTER_AREA)
        cv2.putText(im,str(f),(6,21),cv2.FONT_HERSHEY_SIMPLEX,.52,(255,255,255),1,cv2.LINE_AA)
        return im
    ims=[small(f) for f in frames]
    result=np.vstack([np.hstack(ims[i:i+cols]) for i in range(0,len(ims),cols)])
    cv2.imencode('.jpg',result,[1,94])[1].tofile(here/out)
def diff(tag):
    ims=[read(tag,f)[roi] for f in range(join-4,join+3)]
    print(tag,[round(cv2.absdiff(x,y).mean(),3) for x,y in zip(ims,ims[1:])])
def build():
    sheet('before',[124274,124275,124276,124292],'before.jpg')
    diff('before')
    probe(source,1080)
    probe(prev,318)
    probe(old,count)
    refs=list(decode(source,start-1,count+1,True))
    a,b=list(decode(prev,278,2))
    assert np.array_equal(a[roi],refs[0]) and np.array_equal(b[roi],refs[1])
    tmp=here/new.name
    cmd=[ff,'-v','error','-y','-f','rawvideo','-pix_fmt','rgba','-s','1920x1080','-r','60','-i','pipe:0','-an','-vf','setsar=1','-c:v','qtrle','-g','120','-pix_fmt','argb','-threads','4','-movflags','+faststart',tmp]
    with sp.Popen(cmd,stdin=sp.PIPE) as writer:
        for j,im in enumerate(decode(old,0,count)):
            if j==0:
                print('seam',start-1, 'to',408,'corrected to',start)
                assert np.array_equal(im[roi],refs[408-start+1])
            out=im.copy()
            out[roi]=refs[j+1]
            if j==0:assert np.array_equal(out,b)
            writer.stdin.write(out.tobytes())
        writer.stdin.close()
        assert writer.wait()==0
    probe(tmp,count)
    for j,(x,y) in enumerate(zip(decode(old,0,count),decode(tmp,0,count))):
        assert np.array_equal(x[:,:,3],y[:,:,3])
        assert np.array_equal(y[roi],refs[j+1])
        if j==count-1:assert y[:,:,3].max()==0
    print('all 46 source frames and alpha verified')
    if not new.exists():os.link(tmp,new)
    assert os.path.samefile(tmp,new)
if __name__=='__main__':build()

