from publish import *
import gzip,xml.etree.ElementTree as E
s=(w.parent/'chapter-six-intuition/verify.py').read_text('utf-8-sig')
exec(s[s.index('def track_rows'):s.index('before=w/')])
T=4233600000
def check():
    project=root/'剪辑/传送门.prproj'
    before=w/'before.prproj'
    tracks=track_rows(project)
    for a,b,name in cuts:
        tracks.remove(('传送门','VideoClipTrack','0','ClipItems',(a+base)*T,(b+base)*T))
    assert tracks==track_rows(before)
    print('Other track positions unchanged:',len(tracks))
    print('The new cuts:', [(base+a,base+b) for a,b,name in cuts])
    def flabel(n):return w/f'pr-{base+n}.png'
    frames=[];errs=[]
    for f in samples:
        path=flabel(f)
        im=Image.open(path).convert('RGB')
        if f>=0:
            a,b,name=next(cut for cut in cuts if cut[0]<=f<cut[1])
            raw=sp.check_output([ff,'-v','error','-ss',str((f-a)/60),'-i',media/name,'-frames:v','1','-vf','scale=480:270:in_color_matrix=bt709:in_range=tv:out_range=pc:flags=lanczos','-pix_fmt','rgb24','-f','rawvideo','-'])
            ref=np.frombuffer(raw,np.uint8).reshape((270,480,3))
            candidate=np.asarray(im.resize((480,270),Image.Resampling.LANCZOS))
            e=np.mean(abs(candidate[:230].astype(float)-ref[:230]))
            errs.append((round(e,3),f))
        if f in [-1,0,21,76,133,238,239,400,555,583,612,647,674,706,832]:
            frames.append(np.array(im.resize((480,270),Image.Resampling.LANCZOS)))
    print('MAE from PR compared to BT.709 source, except subtitle area',errs)
    Image.fromarray(np.vstack([np.hstack(frames[i:i+3]) for i in range(0,len(frames),3)])).save(w/'pr-review.jpg',quality=94,subsampling=0)
    assert max(errs)[0]<5,max(errs)
    for a,b in [(238,239),(555,556)]:
        err=abs(rgb(flabel(a))-rgb(flabel(b))).mean()
        print('cut',a,b,'RGB change',err);assert err<1
def check_model():
    ds=[];px=[];ypos=[];diff=[]
    for k in range(556,833):
        u,b,g,x,y,xb,ub,yb=events(k)
        assert abs(b-motion(u)[1])<1e-12
        assert abs(y-yb)<4e-9
        # Back-transform both highlighted events to their untranslated worldlines.
        assert abs(g*(x+b*y)-motion(u)[0])<1e-8
        assert abs(g*(xb+b*yb)-motion(ub)[0]-spacing)<1e-8
        for ps in paths(k):
            points=O+D*ps
            assert (np.min(points-P,axis=0)>12).all()
            assert (np.max(points-P,axis=0)<np.array(size)-12).all()
        ds.append(xb-x);ypos.append(y);diff.append(abs(y-yb))
    assert np.all(np.diff(ypos)>=0)
    print('Checked',len(ds),'simultaneous frames, max |c dt|',max(diff),'metres')
    print('start, max, min, end',ds[0],max(ds),min(ds),ds[-1])
if __name__=='__main__':
    check_model()
    if '--project' in sys.argv:check()
