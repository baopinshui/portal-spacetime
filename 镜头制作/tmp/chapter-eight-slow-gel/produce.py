from overhead import *
from concurrent.futures import ThreadPoolExecutor
def make(n):
 cam=Scene(2)
 now=time.time()
 count=[376,324][n]
 if n==1:
    executor=ThreadPoolExecutor(1)
    jobs={70:executor.submit(loadmesh,70),71:executor.submit(loadmesh,71)}
    def prefetch(c,j):
        if j<393:jobs[j+2]=executor.submit(loadmesh,j+2)
        return jobs.pop(j).result()
    stereo.packet=prefetch
    # The first frame of the fade has no material.
    jobs[72]=executor.submit(loadmesh,72)
 with encoder(wd/new[n],count) as enc,open(wd/f'log{n}.csv','w') as log:
    for i in range(count):
        pic,st=shot(i,cam) if n else change(i+1733,cam)
        assert np.isfinite(st).all() and st[1]<.001 and st[2]>0
        print(i,*st,sep=',',file=log)
        enc.write(pic.tobytes())
        if i%20==0:print(i,round(time.time()-now,1),st,flush=True)
 if n==1:executor.shutdown()
if __name__=='__main__':make(int(sys.argv[1]))
