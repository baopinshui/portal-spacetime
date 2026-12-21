from refs import *
import json
from scipy.interpolate import CubicSpline
old=p.parent/'chapter-six-local-choice'
orb=p.parent/'chapter-seven-manual-cue'
def ease(x):
    x=np.clip(x,0,1)
    return x**3*(10+x*(-15+6*x))
def phase(n):
    # A stationary eye and the original orbital path coincide at orbit frame 287.
    # Restore the original speed and position at orbit frame 341.
    u=np.clip((n-362)/108,0.,1.)
    return 287+108*u**4*(2.5+u*(-3+u))+max(0.,n-470)
def make():
    post=json.loads((orb/'poses.json').read_text('utf8'))
    assert abs(phase(470)-341)<1.e-7 and phase(555)==426
    n=np.arange(492);s=[phase(k) for k in n]
    def get(name):return CubicSpline(np.arange(len(post)),[f[name] for f in post],axis=0)(s)
    f0=360/np.pi*np.arctan(960/1164)
    frames=[dict(q=q.tolist(),aim=a.tolist(),fov=f0+(89.-f0)*ease(k/342)) for k,(q,a) in enumerate(zip(get('q'),get('aim')))]
    src=(old/'scene.html').read_text('utf8')
    i=src.rindex('  function pose(k){');j=src.index('  window.compoundFrame=',i)
    src=src[:i]+'  const continuation='+json.dumps(frames,separators=(',',':'))+""";
  function pose(k){
    const {q,aim,fov}=continuation[k];
    camera.reset({chart:0,pair:0,q},unit(sub(aim,q)),[0,1,0]); camera.setMode('static');
    camera.coordinateTime=lab(2696+k);settings.fov=fov;
    return {q,aim,T:camera.coordinateTime,fov};
  }
"""+src[j:]
    src=src.replace('image/jpeg\',.977','image/png\'')
    a=src.rindex('  const samples=');b=src.index('.map(k=>',a)
    src=src[:a]+'  const samples=[0,277,342,362,416,470,489]'+src[b:]
    (p/'scene.html').write_text(src,'utf8')
    driver=(old/'render.cjs').read_text('utf8')
    driver=driver.replace("path.join(dir,'chrome-')","path.join(os.tmpdir(),'six-cont-')").replace('range(0,3290)','range(0,490)').replace("(mode==='probe'?'.png':'.jpg')","'.png'").replace('if(i%100===0)','if(i%40===0)')
    (p/'render.cjs').write_text(driver,'utf8')
if __name__=='__main__':make()
