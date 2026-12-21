import cv2,sys,numpy as np
c=cv2.VideoCapture(sys.argv[1])
print(c.get(3),c.get(4),c.get(5),c.get(7))
out=[]
for i in range(24):
 c.set(1,60*i+5);ok,im=c.read()
 if not ok:break
 a=cv2.resize(im,(282,204),interpolation=cv2.INTER_AREA)
 cv2.putText(a,str(i),(3,18),0,.6,(0,255,255),1)
 out.append(a)
c.release()
cv2.imwrite('sample.jpg',np.vstack([np.hstack(out[i:i+4]) for i in range(0,len(out)-3,4)]))
