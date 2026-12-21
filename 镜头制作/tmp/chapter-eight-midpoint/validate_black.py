from finish import *

def check_all():
 cv.setNumThreads(1)
 old=scratch/'master'
 sample=cv.imread(str(old/'0134.png'))
 y,x=np.indices(sample.shape[:2],dtype=np.int16)
 stripe=sample[520:529,728][(y-520-x+728)%9]
 def full_pattern(image):
  m=cv.inRange(cv.absdiff(image,stripe),(0,0,0),(0,0,0))
  return cv.erode(m,np.ones((3,3),np.uint8))
 report=[]
 for k in range(seq.N):
  file='%04d.png'%k
  start=time.monotonic()
  while not (source/file).exists():
   if time.monotonic()-start>120 or 'black error' in Path('render.log').read_text('utf8'):
    raise RuntimeError(file)
   time.sleep(.3)
  a,b=[cv.imread(str(p/file)) for p in (old,source)]
  assert a.shape==b.shape==(1080,1920,3)
  m=full_pattern(a)
  orig=cv.countNonZero(m)
  left=cv.countNonZero(full_pattern(b))
  dark=cv.countNonZero(cv.bitwise_and(m,cv.inRange(b,(0,0,0),(0,0,0))))
  diff=cv.absdiff(a,b)
  report.append([k,orig,left,dark,cv.countNonZero(cv.inRange(diff,(0,0,0),(0,0,0)))])
  if k in [0,112,134,156,173,197,198,278,420,579]:
   print(k,'old',orig,'remaining',left,'true black',dark,'same pixels',report[-1][-1],flush=True)
  if k==134:assert np.all(b[490:548,704:780]==0)
  if k==198:
   print('first pass of both faces',np.sum(report,axis=0),flush=True)
 data=np.asarray(report)
 np.savetxt('black-check.txt',data,fmt='%d')
 print('summary',data.sum(axis=0),'peak different pixels',1920*1080-min(data[:,-1]),flush=True)
 assert (data[:,2]==0).all()
 assert (data[:,1]==data[:,3]).all()
 assert (np.nonzero(data[:,1])[0]==np.arange(116,198)).all()

if __name__=='__main__':
 check_all()
 for i in range(180):
  if staged(0).is_file():break
  time.sleep(.5)
 quality()
 preview(getlines())
