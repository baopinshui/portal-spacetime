from lens import *
import cv2
def scene(s):
    s.view(9.1,24.,99,-.85,-2.40,3.)
    img,m,stats=s.picture(3.65)
    assert np.isfinite(stats).all() and not stats[:,:,0].any() and stats[:,:,2].max()<1e-3
    # Affine integration is done separately from the display transfer. Divide by total spatial length in the comoving orthonormal frame.
    valid=m[:,:,2]>0
    mean=np.divide(m[:,:,0],m[:,:,2],out=np.zeros_like(m[:,:,0]),where=valid)
    mean*=15/(8*.3)*(1/R0-1/R1)
    assert mean.max()<.27001
    print('Stats',stats.max(axis=(0,1))[:3],np.percentile(mean[valid],[0,25,50,80,100]),flush=True)
    for side in [0,1]:
        h=img.shape[0]//2
        v,u=np.nonzero(valid[side*h:(side+1)*h]);print('face',side,'bounds',np.round(np.array([u.min(),u.max(),v.min()+h*side,v.max()+h*side])*540/h))
    # Preserve translucency where rays just graze the surface of the disk.
    mix=np.minimum(m[:,:,2]*18,1.)[:,:,None]
    shade=color(mean/.27)
    glow=img.astype(float)*.27
    glow=glow*(1-mix)+mix*shade
    return [cv2.resize(p,(960,1080),interpolation=cv2.INTER_AREA).astype(np.uint8) for p in [img,glow]]
if __name__=='__main__':
    cam=Lens(3840)
    a,b=scene(cam)
    Image.fromarray(a).save('clear.png');Image.fromarray(b).save('shaded.png')
    Image.fromarray(np.hstack([a,b])).resize((1280,720),Image.Resampling.LANCZOS).save('plate.jpg',quality=96)

