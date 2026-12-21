from batch import *
import batch,render,math
from model import A,U,D,Z,delta,dist,rc,smooth,timing,C,turn,cos,sin,atan2,acosh
def approach(k):
    t,eye,pitch,fov=camera(k)
    if k<=354:return t,eye,pitch,fov
    # Descend on the inner part of the orbit.
    travel=smooth(k,354,1120)
    lower=smooth(k,602,1090)
    az=orbit.az(664+k)+.32*smooth(k,510,1010)-.65*smooth(k,865,1680)
    d=dist-(dist-4.15)*travel
    y=.12-2.94*lower
    eye=(-8.9+d*sin(az),y,d*cos(az))
    r=A+3.18+y
    delay=A*acosh(1+((r-(A+Z))**2+d*d)/(2*r*(A+Z)))/C
    t=timing(k)+delay
    def angle(h):return math.degrees(atan2(h*h-r*r+d*d,2*r*d))
    lo,hi=angle(D),angle(U)
    pitch=(lo+hi)*.5-2.55*smooth(k,420,770)-6.*smooth(k,400,675)*(1.-smooth(k,685,920))-1.7*smooth(k,720,1050)-9.*smooth(k,1110,1350)
    fov=fov+(120.-fov)*smooth(k,476,923)
    return t,eye,pitch,fov
batch.camera=approach
render.camera=approach
def test():
    times=np.array([approach(k)[0] for k in range(354,count)])
    print('min dt',np.diff(times).min())
    sc=Renderer(1)
    sheet=Image.new('RGB',(1500,1352))
    for j,k in enumerate([490,575,650,725,785,840,910,960,1010,1060,1110,1160,1200,1250,1300,1350,1410,1470,1540,1594]):
        t,eye,pitch,fov=approach(k)
        rgb,m=sc.picture(k)
        print(k,round(t,2),np.round(eye,2),round(pitch,2),round(fov,1),m[0],flush=True)
        sheet.paste(Image.fromarray(rgb).resize((300,338),Image.Resampling.LANCZOS),(j%5*300,j//5*338))
        sheet.save(work/'try.jpg',quality=95)
def run():
    folder=work/'close'
    folder.mkdir(exist_ok=True)
    cam=Renderer(2);resolveFrame=resolve(cam)
    coarse=cam.p['uStep'].value
    cam.p['budget'].value=32768
    start=time.time()
    with (work/'approach.csv').open('a',newline='') as f:
        log=csv.writer(f)
        for k in range(354,count):
            p=folder/f'{k}.rgb'
            if p.exists():continue
            # Resolve the lower rim at grazing incidence with a tighter uniform error scale.
            cam.p['uStep'].value=.0015 if approach(k)[1][1]<-2.21 else coarse
            rgb,stats=draw(cam,resolveFrame,k)
            rgb.tofile(p.with_suffix('.part'))
            p.with_suffix('.part').rename(p)
            t,eye,pitch,fov=approach(k)
            log.writerow([k,*stats,t,*eye,pitch,fov])
            if k%60==0 or k==1594:print(k,time.time()-start,stats,flush=True);f.flush()
if __name__=='__main__':
    if '--test' in sys.argv:test()
    else:run()
