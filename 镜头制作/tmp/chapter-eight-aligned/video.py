from pathlib import Path
import sys
work=Path(__file__).resolve().parent
prior=work.parent/'chapter-eight-ground-drop'
sys.path.insert(0,str(prior))
from assemble import *
from replay import ff
from export import rows as srcRows
early=tmp/'chapter-eight-clock-orbit'
old_bg=json.loads((early/'edits.json').read_text('utf8'))[0][3]
cases={'A':'A_上下门对齐_原环绕.mp4','B':'B_上下门对齐_靠近下门仰看.mp4'}
links=[[base-664,base,old_bg,old_bg.replace('.mp4','_门对齐.mp4')]]+[[a,b,n,n.replace('.mp4','_门对齐.mp4')] for a,b,n,_,_ in srcRows]
frames=[-664,-580,-232,-86,-60,-1,0,167,232,356,419,450,496,590,722,748,840,910,970,987,1047,1048,1090,1091,1160,1260,1342,1343,1480,1594]
def readcam(k,version):
    loc=work/('close' if version=='B' and k>=354 else 'rays')/f'{k}.rgb'
    return np.fromfile(loc,np.uint8).reshape(1080,width(k),3)
def pic(k,version):
    if k>=0:return frame(k,readcam(k,version))
    import background
    n=k+664
    size=(960,540) if k<-102 else (1920,1080)
    image=Image.frombytes('RGB',size,(work/'rays'/f'{k}.rgb').read_bytes())
    background.plate=image.resize((1920,1080),Image.Resampling.BILINEAR) if k<-102 else image
    return background.frame(n)
def clip(a,b,nm,v):
    dst=work/v/nm
    dst.parent.mkdir(exist_ok=True)
    if dst.exists():
        proof(dst,b-a,(1920,1080))
        return
    with encoder(dst,b-a,crf=12 if a<base else 13) as enc:
        for k in range(a-base,b-base):
            im=pic(k,v)
            if k in frames:im.resize((480,270),Image.Resampling.LANCZOS).save(work/v/f'ref{k}.png')
            enc.write(im.tobytes())
            if k%80==0:print(k,flush=True)
def full(v):
    join=work/v/'join.txt'
    join.write_text(''.join("file '"+row[3]+"'\n" for row in links[1:]),'utf8')
    sp.run([ff,'-v','error','-y','-f','concat','-safe','0','-i',join,'-c','copy','-movflags','+faststart',work/cases[v]],check=True)
    proof(work/cases[v],count,(1920,1080))
if __name__=='__main__':
    v=sys.argv[1]
    if v=='early':
        clip(*links[0][:2],links[0][3],'A')
    else:
        for a,b,original,nm in links[1:]:
            if v=='B' and b<=base+354 and not (work/v/nm).exists():
                (work/v).mkdir(exist_ok=True)
                os.link(work/'A'/nm,work/v/nm)
            clip(a,b,nm,v)
        full(v)
