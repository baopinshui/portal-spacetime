from project import *
from PIL import Image
for n in [950,1230,1590,1925]:
 v.set(1,n);ok,im=v.read();m=cv2.imdecode(np.fromfile(d/f'legacy/m{n}.png',np.uint8),1)
 g=m[:,:,1]/255.;bg=im.copy();x=m[:,:,1].max()
 if x>5: im=np.clip(im-(im.astype('float32')-np.array([70,72,85]))*g[:,:,None],0,255).astype(np.uint8)
 else:
  yy,xx=np.where(m[:,:,2]>0);print(n,len(xx),list(zip(xx,yy))[:8])
 o=np.hstack([cv2.resize(bg,(520,292)),cv2.resize(im,(520,292))]);cv2.imencode('.jpg',o)[1].tofile(str(d/f'legacy-grid{n}.jpg'))
