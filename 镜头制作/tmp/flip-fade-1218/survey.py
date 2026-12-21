from impact import *
sys.path.insert(0,str(w.parent/'chapter-eight-title'))
import recap as r
from concurrent.futures import ThreadPoolExecutor
rows=read()
dest=w/'checks'
dest.mkdir(exist_ok=True)
def seq(j):
 v,a,b,o,p,st,q=rows[j]
 if (dest/f'{j}.npz').exists():return
 W,H=384,216
 cmd=[r.ff,'-v','error','-nostdin','-threads','3','-ss',str(o/60),'-i',p,'-an','-filter_threads','1','-vf',f'scale={W}:{H}:in_color_matrix=bt709:in_range=tv:out_range=pc:flags=area','-fps_mode','passthrough','-frames:v',str(b-a),'-pix_fmt','rgb24','-f','rawvideo','pipe:1']
 metric=[]; frames=[];best=0
 with sp.Popen(cmd,stdout=sp.PIPE,bufsize=W*H*6) as pipe:
    for f in range(b-a):
     data=pipe.stdout.read(W*H*3)
     if not data:break
     im=np.frombuffer(data,np.uint8).reshape(H,W,3)
     low=cv2.inRange(im,(235,0,231),(255,30,255))
     mid=cv2.inRange(im,(173,0,197),(255,70,255))
     pink=cv2.inRange(im,(198,0,244),(255,148,255))
     red=cv2.inRange(im,(65,0,0),(255,15,15))
     y=[cv2.countNonZero(t) for t in (low,mid,pink,red)]
     if f==0 or 2*y[0]+y[1]+y[2]>best or f==(b-a)//2 and best==0:
      best=max(best,2*y[0]+y[1]+y[2])
      frame=im.copy();peak=f
     metric.append(y)
     if f in [0,(b-a)//2,b-a-1]:frames.append(im.copy())
 assert pipe.returncode==0 and len(metric)==b-a,(j,len(metric),b-a)
 val=np.array(metric)*100/(W*H)
 np.savez(dest/f'{j}.npz',vals=val,peak=peak)
 cv2.imwrite(str(dest/f'{j}.jpg'),np.hstack([*frames,frame])[:,:,::-1],[cv2.IMWRITE_JPEG_QUALITY,95])
 print(j,tc(a+peak),np.around(val.max(0),2),flush=True)
if __name__=='__main__':
 with ThreadPoolExecutor(max_workers=2) as ex:list(ex.map(seq,[*range(323,364),*range(368,375),*range(422,428)]))
