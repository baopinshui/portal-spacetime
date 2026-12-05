from project import *
n=1925;v.set(1,n);ok,im=v.read()
g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY);a=cv2.medianBlur(g,5).astype(float)
t=np.zeros_like(g);cv2.polylines(t,[np.round(project(n,ring(.41))*16).astype('int32')],True,255,5,cv2.LINE_8,4)
roi=(t>0)&(a-g>10)&(a>210)&(im[:,:,2].astype(float)-im[:,:,0]<38)
m=cv2.imdecode(np.fromfile(d/f'legacy/m{n}.png',np.uint8),1)[:,:,2]
print('rim anomalous',np.sum(roi))
for rad in [1,2,3,5]:
 box=np.ones((2*rad+1,)*2,'uint8');print(rad,np.sum(roi&(cv2.dilate(m,box)>0)))
