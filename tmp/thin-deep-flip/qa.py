from pathlib import Path
import numpy as np,cv2,json
d=Path('tmp/thin-deep-flip')
def load(p,w=480,h=270):
 return cv2.resize(cv2.imdecode(np.fromfile(p,np.uint8),cv2.IMREAD_COLOR),(w,h),interpolation=cv2.INTER_AREA).astype('float32')
def diff(x,y):
 delta=np.abs(x-y)
 return [round(float(half.mean()),2) for half in np.hsplit(delta,2)]
if __name__=='__main__':
 fps=60;files=sorted((d/'delivery').glob('f*.jpg'));assert len(files)==542
 prev=load('tmp/orbit-back-follow/final/f0758.jpg');record=[]
 for i,path in enumerate(files):
  assert path.stem==f'f{i:04d}'
  frame=load(path)
  record.append([i,*diff(prev,frame)])
  assert np.std(frame[:,:240])>12 and np.std(frame[:,240:])>12
  prev=frame
 print('frames',len(files),'join',record[0],'max left/right',max(record,key=lambda x:x[1]),max(record,key=lambda x:x[2]))
 for i in [203,204,205,378,414,431]:
  if i<len(files):print(record[i])

