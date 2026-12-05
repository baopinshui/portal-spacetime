from project import *
n=1925;v.set(1,n);ok,im=v.read();out=im.copy()
p=project(n,ring(.41))
cv2.polylines(out,[np.round(p*16).astype('int32')],True,(0,100,240),1,cv2.LINE_AA,4)
g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype('float32')
for x in [280,380,480,580,680]:
 y=p[np.abs(p[:,0]-x)<4,1].min();yy=round(y);print(x,y,'near vals',g[yy-6:yy+7,x].astype(int).tolist())
crop=(slice(190,380),slice(160,680))
cv2.imencode('.png',np.vstack([im[crop],out[crop]]))[1].tofile(str(d/'register.png'))
