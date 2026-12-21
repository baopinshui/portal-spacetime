from scene import *
import time
from concurrent.futures import ThreadPoolExecutor
def test_motion():
    markers=[];residual=[];history=[]
    for f in range(n):
        Oa,unit,phi,y,b=geometry(f)
        eta=stage(f)[2]
        for ps,rad in [(y,R),(b,Q)]:
            if ps is None:continue
            assert np.all(ps>=(P+16)) and np.all(ps<=P+size-16)
            h,u=((ps-Oa)/unit).T
            residual.append(np.max(abs(h*h-u*u-rad**2)))
            # Every stroke starts at lab time zero, on the moving h-axis.
            assert abs(u[0]+tanh(phi)*h[0])<1e-10
        if penstart<f<=penstop:
            markers.append(np.r_[Oa+unit*[R,0],b[-1]])
            assert np.linalg.norm((b[-1]-Oa)/unit-[Q,0])<1e-9
            assert abs(eta-phi)<1e-12
        if b is not None:
            h,u=(b[-1]-Oa)/unit
            history.append(sinh(phi)*h+cosh(phi)*u)
            assert abs(cosh(phi)*h+sinh(phi)*u-Q*cosh(eta))<1e-9
    assert np.max(np.ptp(markers,axis=0))<1e-9
    assert max(residual)<1e-10
    assert min(np.diff(history))>-1e-10 and abs(history[-1]-Utop)<1e-10
    print('stationary yellow, blue',markers[0],'frames',len(markers),'max h²-u² residual',max(residual),flush=True)
    assert np.array_equal(last.pinned(276),frame(0))
def render():
    test_motion()
    now=time.time()
    still=frame(rest)
    with ThreadPoolExecutor(max_workers=2) as pool:
        for a,b,name in cuts:
            path=export/name
            if path.exists():
                proof(path,b-a);continue
            tmp=export/('render_'+name)
            with encode(tmp) as stream:
                queue=[pool.submit(frame,k) for k in range(a,a+3)]
                for k in range(a,b):
                    pic=queue.pop(0).result() if k<rest else still
                    if k+3<min(b,rest):queue.append(pool.submit(frame,k+3))
                    stream.write(memoryview(pic))
                    if k%120==0:print(k,round(time.time()-now,1),flush=True)
            proof(tmp,b-a);tmp.rename(path)
    (folder/'edits.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
    join=export/'join.txt'
    join.write_text(''.join("file '"+name+"'\n" for _,_,name in cuts),'utf8')
    preview=folder/'匀加速双门_等距描线.mp4'
    sp.run([ff,'-v','error','-y','-f','concat','-safe','0','-i',join,'-c','copy','-movflags','+faststart',preview],check=True)
    proof(preview,n)
    print('Elapsed',round(time.time()-now,1))
if __name__=='__main__':render()
