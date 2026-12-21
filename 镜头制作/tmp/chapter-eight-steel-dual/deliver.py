from steelmark import *
import re,shutil,subprocess as sp
first=138253
points=[0,186,399,651]
names=['钢块接近_提前绕拍','钢块撞框_受撞面','钢块反弹_应力与塑性应变']
plan=[[first+a,first+b,'第八节_'+n+'.mp4','',0] for n,a,b in zip(names,points,points[1:])]
def make():
 cam=Scene(2)
 now=time.time()
 for a,b,name,_,v in plan:
    if (W/name).exists():proof(W/name,b-a,(1920,1080));continue
    with encoder(W/name,b-a) as enc,open(W/f'log{a}.csv','w') as log:
        for k in range(a-first,b-first):
            im,st=film(k,cam)
            assert np.isfinite(st).all() and st[1]<.001 and st[2]>0, (k,st)
            print(k,*st,file=log,sep=',')
            enc.write(im.tobytes())
            if k%25==0:print(k,round(time.time()-now,1),st,flush=True)
def prep():
 prevDir=W.parent/'chapter-eight-gel-split'
 for n in ['relink.jsx','match.py','review.py']:
    s=(prevDir/n).read_text('utf8').replace(prevDir.name,W.name).replace('477:479','492:495')
    (W/n).write_text(s,'utf8')
 s=(data/'check.jsx').read_text('utf8').replace(data.name,W.name)
 s=re.sub(r'var samples=\[.*?\]', 'var samples='+str([first+i for i in [-1,0,125,185,186,230,260,277,314,340,398,399,432,450,454,503,563,650]]),s)
 (W/'check.jsx').write_text(s,'utf8')
 old=json.loads((data/'edits.json').read_text('utf8'))
 rows=[[a,b,previous[2],name,0] for (a,b,name,_,v),previous in zip(plan,old)]
 (W/'edits.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
def package():
 for a,b,name,_,v in plan:
    proof(W/name,b-a,(1920,1080))
    st=np.loadtxt(W/f'log{a}.csv',delimiter=',')
    assert len(st)==b-a
    print(st.min(0),st.max(0))
    if (media/name).exists():assert (W/name).read_bytes()==(media/name).read_bytes()
    else:shutil.copy2(W/name,media/name)
 out=W/'钢块撞框_双重色图.mp4'
 j=W/'join.txt'
 j.write_text(''.join("file '"+name+"'\n" for _,_,name,_,v in plan),'utf8')
 if not out.exists():sp.run([ff,'-v','error','-n','-f','concat','-safe','0','-i',j,'-c','copy','-movflags','+faststart',out],check=True)
 proof(out,651,(1920,1080))
if __name__=='__main__':
 prep()
 make()
 package()
