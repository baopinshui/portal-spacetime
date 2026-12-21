from pathlib import Path
import json, os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw
import cv2
w=Path(__file__).resolve().parent
rows=json.loads((w/'timeline.json').read_text('utf-8-sig'))['list'][:266]
def snap(job):
    i,r=job
    width,height=145,82
    pic=Image.new('RGB',(width*3,height+17),'#161616')
    d=ImageDraw.Draw(pic);d.text((2,0),str(i)+'   '+str(int(r['a'])),fill='white')
    fn=r['path']
    if not os.path.isfile(fn):return pic
    if Path(fn).suffix.lower() in ('.jpg','.png','.jpeg'):
        im=Image.open(fn).convert('RGB').resize((width,height));pic.paste(im,(0,17))
    else:
        cap=cv2.VideoCapture(fn,cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,1])
        fps=cap.get(cv2.CAP_PROP_FPS) or 60
        for n,frac in enumerate((.025,.5,.975)):
            t=(r['ip']+(r['op']-r['ip'])*frac)/60
            cap.set(cv2.CAP_PROP_POS_FRAMES,max(0,min(cap.get(7)-1,round(t*fps))))
            ok,im=cap.read()
            if ok:pic.paste(Image.fromarray(cv2.resize(im,(width,height),interpolation=cv2.INTER_AREA)[:,:,::-1]),(n*width,17))
        cap.release()
    return pic
if __name__=='__main__':
    with ThreadPoolExecutor(6) as pool:
        for base in range(0,len(rows),27):
            ix=list(enumerate(rows[base:base+27],base))
            sheet=Image.new('RGB',(435*3,99*9),'#282828')
            for i,im in enumerate(pool.map(snap,ix)):sheet.paste(im,(i%3*435,i//3*99))
            sheet.save(w/f'shots-{base:03}.jpg',quality=87)
