from audit import *
from PIL import Image
frames=[3846,5730,8580,12370,15060,16290,17755]
ims=[]
for f in frames:
 p=B/f'pr{f}.png'
 im=cv2.imdecode(np.fromfile(str(p),np.uint8),1)
 assert im.shape==(1080,1920,3)
 ims.append(cv2.resize(im,(480,270),interpolation=cv2.INTER_AREA))
old=cv2.imdecode(np.fromfile(str(O/'desk-signature/pr3846.png'),np.uint8),1).astype('float32')
new=cv2.imdecode(np.fromfile(str(B/'pr3846.png'),np.uint8),1).astype('float32')
marked=cv2.imdecode(np.fromfile(str(O/'desk-signature-outline/marked223.png'),np.uint8),1).astype('float32')
clean=cv2.imdecode(np.fromfile(str(O/'desk-signature-outline/clean223.png'),np.uint8),1).astype('float32')
delta=marked-clean;mask=np.max(delta,axis=2)>12
ratio=np.sum(delta[mask]*(new-old)[mask])/np.sum(delta[mask]**2)
print('Premiere output agreement with approved watermark:',round(float(ratio),3))
assert .65<ratio<1.45
for j,im in enumerate(ims):
 a,b,t,p=next(z for z in clips if z[0]<=frames[j]<z[1])
 c=cv2.VideoCapture(str(media(clips.index((a,b,t,p)))));small=cv2.resize(grab(c,frames[j]-a),(480,270),interpolation=cv2.INTER_AREA);c.release()
 u,v=im[:230],small[:230]
 corr=np.corrcoef(u.ravel(),v.ravel())[0,1]
 print(frames[j],round(corr,4));assert corr>.973
cv2.imencode('.jpg',np.vstack([np.hstack([ims[0],ims[1]]),np.hstack([ims[3],ims[-1]])]),[1,92])[1].tofile(str(B/'水印回读预览.jpg'))
