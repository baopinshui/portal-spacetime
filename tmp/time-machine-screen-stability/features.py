from track import *
cv2.setNumThreads(2)
def read(f):
 return cv2.imdecode(np.fromfile(f,np.uint8),cv2.IMREAD_GRAYSCALE)
def measure(files):
 end=files[-1];a=read(end);q=track(cv2.cvtColor(a,cv2.COLOR_GRAY2BGR)).astype('float32').reshape(-1,1,2)
 term=(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,40,.005)
 def snap(im,pts):return cv2.cornerSubPix(im,pts,(6,6),(-1,-1),term).copy()
 q=snap(a,q);out=[q]
 for f in files[-2::-1]:
  b=read(f);nxt,ok,_=cv2.calcOpticalFlowPyrLK(a,b,q,None,winSize=(27,27),maxLevel=3,criteria=term)
  assert ok.all()
  q=snap(b,nxt);a=b;out.append(q)
 return np.array(out[::-1])[:,:,0,:]
def summarize(tr):
 xy=tr.mean(1);tail=xy[-1];print('start, end',xy[0],tail,'max overshoot R/U',max(xy[:,0]-tail[0]),max(tail[1]-xy[:,1]),'worst backwards excursion',max(np.maximum.accumulate(xy[:,0])-xy[:,0]),max(xy[:,1]-np.minimum.accumulate(xy[:,1])))
if __name__=='__main__':
 idx=range(2193,2235);before=measure([filename(i) for i in idx]);after=measure([d/'delivery'/f'f{i:04}.jpg' for i in idx])
 summarize(before);summarize(after);print(np.round(after.mean(1)[::3],2))
