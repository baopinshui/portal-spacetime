from survey import *
from pathlib import Path
base=root/'examples/weyl-flight'
def ext(p):
 cmd=[r.ff,'-v','error','-nostdin','-threads','3','-i',p,'-an','-filter_threads','2','-vf','fps=3,scale=320:180:in_color_matrix=bt709:in_range=tv:out_range=pc:flags=area','-pix_fmt','rgb24','-f','rawvideo','pipe:1']
 frames=np.frombuffer(sp.check_output(cmd),np.uint8).reshape(-1,180,320,3)
 counts=[cv2.countNonZero(cv2.inRange(im,(175,0,201),(255,78,255)))for im in frames]
 k=np.argmax(counts).item()
 print(p.name,k/3,counts[k],flush=True)
 return [p.name,k,counts[k]],frames[k]
imgs=[];res=[]
with ThreadPoolExecutor(max_workers=2) as ex:
 for row,img in ex.map(ext,sorted(base.glob('*.mp4'))):
    res.append(row);imgs.append(img)
(w/'extlist.json').write_text(json.dumps(res,ensure_ascii=False),'utf8')
while len(imgs)%3:imgs.append(np.zeros_like(imgs[0]))
cv2.imwrite('ext.jpg',np.vstack([np.hstack(imgs[i:i+3]) for i in range(0,len(imgs),3)])[:,:,::-1])
