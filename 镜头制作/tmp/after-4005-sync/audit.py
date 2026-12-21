from pathlib import Path
import sys,os,shutil,json,difflib
w=Path(__file__).resolve().parent
root=w.parents[1]
sys.path.insert(0,str(w.parent/'line-sync-1217-self'))
from sync import tree,captions,write_srt,pr,src,full,srt,T,tc,visible,clean,Document,X
ref=w.parent/'line-sync-1216-weyl/saved-before.prproj'
def sums(file):
    r,v,m,c,t=tree(file);o=captions(file)
    return v,o
def short(n):return n.split('_',1)[-1].replace('.mp4','').replace('.mov','')
def table(v,o,lo,hi,nms=True):
    for i,(x,y,z) in enumerate(o):
        if y<=lo or x>=hi:continue
        ss=[]
        for k,tr in enumerate(v):
            for n,a,b,ip,op,u in tr:
                if a>=x*T and a<y*T or a<x*T and b>lo*T and a<lo*T and x<=lo:
                    ss.append(f'V{k+1} {int(a/T)}-{int(b/T)}({int(a/T)-x:+}) '+short(n))
        print(i,tc(x),x,y,y-x,z,('   '+'   '.join(ss)) if nms else '')
def metrics(v,o):
    print([len(tr) for tr in v],len(o),tc(o[-1][1]),'gaps',[(i,y,o[i+1][0],o[i+1][0]-y) for i,(x,y,z) in enumerate(o[:-1]) if o[i+1][0]!=y and x>100000])
if __name__=='__main__':
    if not (w/'disk.prproj').exists():shutil.copy2(pr,w/'disk.prproj')
    v,o=sums(pr)
    print('srt',write_srt(o)==srt.read_bytes(),'lines',visible(Document(src))==[t for _,_,t in o])
    metrics(v,o);table(v,o,144175,180000)
    print('non-covered starts by all clips:')
    for i,tr in enumerate(v):
        print(i+1,[(int(a/T),int(b/T),int((b-a)/T)) for a,b in zip([row[2] for row in tr], [row[1] for row in tr[1:]]) if b!=a and b>=144175*T])
