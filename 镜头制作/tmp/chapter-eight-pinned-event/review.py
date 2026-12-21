from pinned import *
from PIL import Image
import gzip,xml.etree.ElementTree as E
src=(work.parent/'chapter-six-intuition/verify.py').read_text('utf-8-sig')
exec(src[src.index('def track_rows'):src.index('before=w/')])
def centroid(image):
    x,y=np.rint(anchor).astype(int)
    r=19
    patch=image[y-r:y+r+1,x-r:x+r+1,:].astype(float)
    # The dark circular rim distinguishes the marker from the moving pencil strokes.
    Y,X=np.mgrid[-r:r+1,-r:r+1]
    keep=(patch[:,:,0]>233)&(patch[:,:,1]>154)&(patch[:,:,2]<88)
    assert keep.sum()>310,keep.sum()
    return np.array([X[keep].mean()+x,Y[keep].mean()+y])
def review(pr):
    vid=work/name
    proof(vid,277)
    sampled={0,20,48,64,91,104,119,131,150,158,180,206,226,254,276}
    imgs=[];err=[];centres=[]
    if pr:
        assert track_rows(work/'before.prproj')==track_rows(root/'剪辑/传送门.prproj')
        print('All track boundaries preserved')
    args=[ff,'-v','error','-xerror','-i',vid,'-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc','-pix_fmt','rgb24','-f','rawvideo','pipe:1']
    with sp.Popen(args,stdout=sp.PIPE) as proc:
        for k in range(277):
            data=proc.stdout.read(W*HH*3)
            fr=np.frombuffer(data,dtype=np.uint8).reshape(HH,W,3)
            if 15<=k<=255:centres.append(centroid(fr))
            if k in sampled:
                im=Image.fromarray(fr)
                if pr:
                    pic=Image.open(work/f'pr-{k+start}.png').convert('RGB')
                    err.append(abs(np.asarray(pic)[:930].astype(float)-fr[:930]).mean())
                    if 15<=k<=255:
                        assert np.linalg.norm(centroid(np.array(pic))-anchor)<1.1
                    im=pic
                imgs.append(np.array(im.resize((448,252),Image.Resampling.LANCZOS)))
        assert not proc.stdout.read(1) and proc.wait()==0
    centres=np.array(centres)
    print('Measured centre range across',len(centres),'opaque frames:',centres.min(0),centres.max(0))
    assert np.max(abs(centres-anchor))<1.1
    if pr:
        print('Program review, max RGB difference',max(err));assert max(err)<5
        cut=abs(rgb(work/f'pr-{start-1}.png')-rgb(work/f'pr-{start}.png')).mean()
        print('First frame delta excluding subtitles:',cut);assert cut<1
    Image.fromarray(np.vstack([np.hstack(imgs[j:j+3]) for j in range(0,15,3)])).save(work/('timeline.jpg' if pr else 'encoded.jpg'),quality=94,subsampling=0)
    if not pr:
        dst=media/name
        if not dst.exists():os.link(vid,dst)
        assert os.path.samefile(dst,vid)
if __name__=='__main__':review('--pr' in sys.argv)
