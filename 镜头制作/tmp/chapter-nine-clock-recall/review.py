from recall import *
def check(src,n,alpha=False,preview=False):
    info=json.loads(sp.check_output([probe,'-v','error','-of','json','-show_entries','stream=codec_name,width,height,avg_frame_rate,nb_frames,pix_fmt,color_space:packet=pts_time,flags',src]))
    d,=info['streams']
    assert [d['width'],d['height'],d['avg_frame_rate'],int(d['nb_frames'])]==([1280,720] if preview else [1920,1080])+['60/1',n]
    assert max(abs(j/60-t) for j,t in enumerate(sorted(float(r['pts_time']) for r in info['packets'])))<1e-6
    if alpha:assert d['codec_name']=='qtrle' and d['pix_fmt']=='argb' and all('K' in z['flags'] for z in info['packets'])
    else:assert d['color_space']=='bt709' and d['pix_fmt']=='yuv420p'
    print(src.name,d,flush=True)
def preview():
    check(p/bg.name,N)
    check(p/tag.name,20,True)
    front=cv.imdecode(np.fromfile(p/fg.name,np.uint8),cv.IMREAD_UNCHANGED)
    assert front.shape==(1080,1920,4)
    g=r.decode(p/tag.name,0,20,(1920,1080),True)
    z=r.decode(hud,235,48,(600,460),True)
    diff={}
    with encoder(p/'preview.mp4',proof=True) as out:
        prev=None
        for k,frame in enumerate(r.decode(before,216,36,(1920,1080)),-36):
            out.write(frame.data);prev=frame
        for k,frame in enumerate(r.decode(p/bg.name,0,N,(1920,1080))):
            pic=frame.copy()
            if k>=431:apply(pic,next(g))
            apply(pic,front,level(k))
            diff[k]=float(cv.absdiff(prev,pic).mean())
            if 38<=k<=404:
                for x in [96,1042]:assert np.array_equal(pic[305:680,x:x+782],front[305:680,x:x+782,:3])
            prev=pic
            out.write(pic.data)
        for k,frame in enumerate(r.decode(after,2973,48,(1920,1080)),N):
            pic=frame.copy()
            apply(pic,params(next(z),k))
            diff[k]=float(cv.absdiff(prev,pic).mean())
            out.write(pic.data);prev=pic
    assert next(g,None)==next(z,None)==None
    print('seams',[(k,round(diff[k],3)) for k in [0,1,2,172,173,174,444,449,450,451,452,453]],'largest',max(diff.items(),key=lambda x:x[1]))
    assert diff[0]<3 and diff[451]<max(diff[452],diff[450])*1.3+1
    check(p/'preview.mp4',36+N+48,preview=True)
    c=cv.VideoCapture(str(p/'preview.mp4'));shots=[]
    for k in range(-36,N+48):
        ok,im=c.read();assert ok
        if k in [-1,0,31,92,172,173,301,406,428,449,451,489]:
            shots.append(cv.resize(im,(416,234),interpolation=cv.INTER_AREA))
    assert not c.read()[0];c.release()
    cv.imwrite('check.jpg',np.vstack([np.hstack(shots[i:i+3]) for i in range(0,12,3)]),[cv.IMWRITE_JPEG_QUALITY,96])
def publish():
    groups=[(p/f.name,f) for tr,x,y,f in spec]+[(p/'preview.mp4',sample)]
    for x,y in groups:assert x.exists() and not y.exists(),(x,y)
    for x,y in groups:os.link(x,y)
if __name__=='__main__':
    if 'publish' in sys.argv:publish()
    else:preview()
