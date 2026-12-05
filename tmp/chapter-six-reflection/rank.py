from pathlib import Path
import os,sys
import numpy as np
import cv2
from PIL import Image,ImageDraw
cache=Path(os.environ['TEMP'])/'portal-ch6-reflection'
folder=cache/sys.argv[1];rows=[]
for f in folder.glob('*.png'):
    m=np.asarray(Image.open(f).convert('RGB'))
    pic=cv2.imread(str(f.with_suffix('.jpg')))
    if pic is None:continue
    mask=(m[:,:,0]==255)&(m[:,:,2]==0)
    width=mask.shape[1];center=mask[mask.shape[0]//2,width//2]
    ink=np.linalg.norm(np.stack(np.gradient(pic.mean(2))),axis=0)
    vivid=ink[mask].mean() if mask.any() else 0
    src=m[:,:,1];ids,counts=np.unique(src[mask],return_counts=True)
    obj=sorted(zip(map(int,counts),map(int,ids)),reverse=True)
    frac=mask.mean();bad=(m[:,:,2]>0).mean()
    score=frac*(.25+vivid/5)*(1 if center else .62)
    rows.append((score,frac,vivid,int(f.stem),center,bad,obj[:4]))
rows.sort(reverse=True)
print('top (fraction, edge, id, center, failed, sources):')
for r in rows[:18]: print(round(r[1],3),round(r[2],2),*r[3:])
print('tag counts example',np.unique(m[:,:,0],return_counts=True),flush=True)
choices=[r[3] for r in rows[:18]]
if len(sys.argv)>2:choices=list(map(int,sys.argv[2].split(',')))
out=Image.new('RGB',(3*308,((len(choices)+2)//3)*185))
draw=ImageDraw.Draw(out)
for i,j in enumerate(choices):
    img=np.asarray(Image.open(folder/f'{j}.jpg').convert('RGB')).copy()
    mask=np.asarray(Image.open(folder/f'{j}.png').convert('RGB'))
    zone=((mask[:,:,0]==255)&(mask[:,:,2]==0)).astype('uint8')
    contours,_=cv2.findContours(zone,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(img,[c for c in contours if cv2.contourArea(c)>8],-1,(255,250,245),1)
    x,y=i%3*308,i//3*185;out.paste(Image.fromarray(img).resize((304,171)),(x,y))
    draw.text((x+3,y+170),f'{j}   {zone.mean()*100:.1f}%',fill='white')
out.save(cache/(sys.argv[1]+'-contact.jpg'),quality=92)
