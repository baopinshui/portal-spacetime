from steelmark import *
import re,shutil,subprocess as sp
first=138253
points=[0,186,399,651]
names=['钢块门外径向接近','钢块撞框应力','钢块塑性压痕与反弹']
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
 prevDir=W.parent/'chapter-eight-gel-impact'
 for n in ['install','check']:
    s=(prevDir/(n+'.jsx')).read_text('utf8').replace(prevDir.name,W.name).replace("0,135477,135820,'第八节_门框潮汐力与分布.mp4'","0,137929,138253,'第八节_低速凝胶撕裂_正俯视.mp4'").replace('门框测厚与凝胶三方向','钢块撞框与反弹')
    s=re.sub(r'var samples=\[.*?\]', 'var samples='+str([first+i for i in [-1,0,105,185,186,303,398,399,449,450,510,650]]),s)
    (W/(n+'.jsx')).write_text(s,'utf8')
 s=(W.parent/'chapter-eight-clean-cut/verify.py').read_text('utf8').replace('477:479','492:495')
 (W/'review.py').write_text(s,'utf8')
 s=(W.parent/'chapter-eight-slow-gel/match.py').read_text('utf8').replace('for start,end,_,name,v','for start,end,name,_,v')
 (W/'match.py').write_text(s,'utf8')
 (W/'edits.json').write_text(json.dumps(plan,ensure_ascii=False),'utf8')
def package():
 for a,b,name,_,v in plan:
    proof(W/name,b-a,(1920,1080))
    st=np.loadtxt(W/f'log{a}.csv',delimiter=',')
    assert len(st)==b-a
    print(st.min(0),st.max(0))
    if (media/name).exists():assert (W/name).read_bytes()==(media/name).read_bytes()
    else:shutil.copy2(W/name,media/name)
 out=W/'钢块撞框与反弹.mp4'
 j=W/'join.txt'
 j.write_text(''.join("file '"+name+"'\n" for _,_,name,_,v in plan),'utf8')
 if not out.exists():sp.run([ff,'-v','error','-n','-f','concat','-safe','0','-i',j,'-c','copy','-movflags','+faststart',out],check=True)
 proof(out,651,(1920,1080))
if __name__=='__main__':
 prep()
 make()
 package()
