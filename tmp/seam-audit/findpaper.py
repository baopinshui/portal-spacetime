from pathlib import Path
import cv2 as cv,numpy as np,os
d=Path('tmp/seam-audit')
r=cv.imdecode(np.fromfile(Path(os.environ['TEMP'])/'codex-clipboard-3d5485d9-0ccc-46c0-9fd6-d01a155ee8ad.png',dtype=np.uint8),1)
v=cv.VideoCapture('tmp/desk-soft-rim/soft.mp4');tmp=cv.cvtColor(r[:125,740:],cv.COLOR_BGR2GRAY);res=[]
for n in range(640,821,3):
 v.set(1,n);ok,im=v.read(); gray=cv.cvtColor(im,cv.COLOR_BGR2GRAY);z=cv.matchTemplate(gray,tmp,cv.TM_CCOEFF_NORMED);_,s,_,(x,y)=cv.minMaxLoc(z);res.append((s,n,x-740,y))
print(sorted(res,reverse=True)[:3],flush=True)
s,n,x,y=max(res)
# reference image has a line at x=557..566, y=130..493; measure at corresponding location.
for name in ['base','cpu','d3d','nomsaa']:
 im=cv.imdecode(np.fromfile(d/'paper'/f'{name}1944.png',dtype=np.uint8),1);red=(im[:,:,2].astype(float)>im[:,:,1].astype(float)+70)&(im[:,:,2]>135)
 for yy in [320,530,740]:
  pass
 # Locate panel's projected centre seam using the outer silhouette at two levels.
 b,g,rr=cv.split(im.astype(np.int16));mask=((rr>147)&(g>148)&(np.abs(g-rr)<15)&(rr-b<54)).astype('uint8')
 # Close the red line before fitting the whole panel.
 mask=cv.morphologyEx(mask,cv.MORPH_CLOSE,np.ones((21,21),np.uint8));conts=cv.findContours(mask,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]
 c=max(conts,key=cv.contourArea);poly=cv.approxPolyDP(cv.convexHull(c),5,True).reshape(-1,2);print(name,poly.tolist())
 x0,y0,w,h=cv.boundingRect(c);roi=im[y0+15:y0+h-15,x0+w//2-55:x0+w//2+55]
 cv.imencode('.png',roi)[1].tofile(str(d/('flat'+name+'.png')))
