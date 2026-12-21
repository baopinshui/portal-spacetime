from pathlib import Path
import cv2,numpy as np,json
w=Path(__file__).resolve().parent
edits=json.loads((w/'edits.json').read_text('utf8'))
def frame(n):
 for start,end,name,_,v in reversed(edits):
    if start<=n<end:
        cap=cv2.VideoCapture(str(w/name));cap.set(1,n-start)
        ok,img=cap.read();cap.release()
        assert ok,name
        return img
def small(a):
 return cv2.resize(a[:935],(384,187),interpolation=cv2.INTER_AREA)
for f in sorted(w.glob('pr-*.png')):
 n=int(f.stem[3:]);src=frame(n)
 if src is None:continue
 live=cv2.imdecode(np.fromfile(f,dtype=np.uint8),cv2.IMREAD_COLOR)
 a=cv2.cvtColor(small(live),cv2.COLOR_BGR2GRAY)
 b=cv2.cvtColor(small(src),cv2.COLOR_BGR2GRAY)
 corr=cv2.matchTemplate(a,b,cv2.TM_CCOEFF_NORMED)[0,0]
 print(n,round(float(corr),4))
 assert np.isfinite(corr) and corr>.95
