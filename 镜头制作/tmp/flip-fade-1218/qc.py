from external import *
from eight import size
cv2.setNumThreads(2)
clips=[*range(323,329),*range(332,364),*range(422,428)]
def pair(j):
 if j<20:
    n,k,c=ext[j];return src/n,item(j),0,None
 else:return Path(rows[j][4]),output(j),rows[j][3],size(j)
def selected(j):
 if j<20:return ext[j][1]*20+9
 if j in [424,427]:return {424:576,427:814}[j]
 return int(np.load(w/f'checks/{j}.npz')['peak'])
def sheet(cliplist,tag):
 grid=[]
 for j in cliplist:
    a,b,off,length=pair(j)
    if not b.exists():continue
    frame=selected(j)
    ims=[]
    for p,k in [(a,frame+off),(b,frame)]:
        cap=cv2.VideoCapture(str(p))
        cap.set(1,k)
        ok,data=cap.read()
        assert ok,p
        cap.release()
        ims.append(cv2.resize(data,(352,198),interpolation=cv2.INTER_AREA))
    patch=np.hstack(ims)
    cv2.putText(patch,str(j)+'  '+str(frame),(8,21),0,.55,(0,0,0),3,cv2.LINE_AA)
    cv2.putText(patch,str(j)+'  '+str(frame),(8,21),0,.55,(255,255,255),1,cv2.LINE_AA)
    grid.append(patch)
 if not grid:return
 if len(grid)%2:grid.append(np.zeros_like(grid[0]))
 cv2.imwrite(str(stage/(tag+'.jpg')),np.vstack([np.hstack(grid[i:i+2])for i in range(0,len(grid),2)]),[cv2.IMWRITE_JPEG_QUALITY,95])
def test(j):
 a,b,off,n=pair(j)
 if j<20:
    check(j)
    n=int(sp.check_output([fp,'-v','error','-show_entries','stream=nb_frames','-of','csv=p=0',a]).strip().rstrip(b','))
 else:assert done(j)
 flag=stage/f'proof{j}.json'
 if flag.exists() and flag.stat().st_mtime>b.stat().st_mtime:return
 W,H=256,144
 cmd=[str(ff),'-hide_banner','-loglevel','error','-nostdin','-xerror','-threads','2','-i',str(b),'-filter_threads','1','-vf',f'scale={W}:{H}:in_color_matrix=bt709:in_range=tv:out_range=pc:flags=area','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1']
 with sp.Popen(cmd,stdout=sp.PIPE,bufsize=2*W*H*3) as proc:
    mn=[];mx=[];ch=[];pink=[]
    last=None
    for f in range(n):
        data=proc.stdout.read(W*H*3)
        assert data,(j,f)
        im=np.frombuffer(data,np.uint8).reshape(H,W,3)
        mn.append(float(im.mean()))
        mx.append(int(im.max()))
        if last is not None:ch.append(float(cv2.absdiff(last,im).mean()))
        pink.append(cv2.countNonZero(cv2.inRange(im,(235,0,231),(255,30,255)))*100/(W*H))
        last=im
    assert not proc.stdout.read(1) and proc.wait()==0
 res=dict(id=j,n=n,minMean=round(min(mn),2),lowestPeak=min(mx),change=round(max(ch),3),peak=int(np.argmax(ch))+1,pinkMax=round(max(pink),3),mean=round(float(np.mean(mn)),2))
 print(res,flush=True)
 if j in (425,427):
    assert [k for k,m in enumerate(mx) if m==0]==list(range(382,420) if j==425 else range(1317,1372)),res
 else:assert res['lowestPeak']>=15,res
 flag.write_text(json.dumps(res))
if __name__=='__main__':
 for j in [*clips,*ids]:
    if pair(j)[1].is_file():
        try:test(j)
        except Exception:traceback.print_exc()
