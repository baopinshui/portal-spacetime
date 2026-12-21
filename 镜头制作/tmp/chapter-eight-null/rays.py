from nullview import *
from batch import Renderer,draw
raw=wd/'raw'
raw.mkdir(exist_ok=True)
def prev():
    cam=Renderer(2)
    cam.p['uStep'].value=.0015
    cam.p['budget'].value=32768
    rgb,a=draw(cam,resolve(cam),1594)
    prev=frame(1594,rgb)
    orig=Image.open(aligned/'B/ref1594.png')
    assert cv2.absdiff(np.asarray(prev.resize(orig.size,Image.Resampling.LANCZOS)),np.asarray(orig)).max()==0
    prev.save(wd/'prev.png')
def start():
    if not (wd/'prev.png').exists():prev()
    cam=Optics(2)
    start=time.time()
    with (wd/'metrics.csv').open('a',newline='') as f:
        for k in range(freeze+1):
            for j in range(1+int(k>111)):
                path=raw/f'{k}-{j}.rgb'
                if path.exists():continue
                rgb,stats=cam.image(k,j)
                rgb.tofile(path)
                csv.writer(f).writerow([k,j,optical(k),*stats])
            if k%20==0 or k==freeze:print(k,time.time()-start,stats,flush=True);f.flush()
if __name__=='__main__':start()

