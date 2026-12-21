from film import *
import json,shutil
from math import cosh,sinh,asinh,sqrt,hypot
def minkowski(T,p,up):
    r=0.;rho=29.;n=0
    target=33. if up else 25.
    s=p/hypot(1,p)
    v=(1. if up else -1.)/hypot(1,p)
    D=1.
    while True:
        eta=max(T,0)/5
        Y=rho*cosh(eta)
        ct=rho*sinh(eta)+min(0,T)*5
        ydot=cosh(eta)*v-sinh(eta)
        tdot=cosh(eta)-v*sinh(eta)
        if ct<=0 or ((Y+ct*ydot/tdot-target)*(1. if up else -1.)<0):
            delta=(target-Y)/ydot
            T=(ct-tdot*delta)/5
            b=0.
        else:
            # Solve (Y+ydot*d)^2 - (ct-tdot*d)^2 = target^2.
            b1=Y*ydot+ct*tdot
            k=Y*Y-ct*ct-target*target
            delta=-k/(b1+math.copysign(sqrt(b1*b1+k*s*s),b1))
            b=asinh((ct-tdot*delta)/target)
            T=5*b
        assert delta>0
        r+=s*delta
        f=tdot*cosh(b)+ydot*sinh(b)
        D/=f
        v=(ydot*cosh(b)+tdot*sinh(b))/f
        s/=f
        if r>=2:return r, T*(target/25 if T>0 else 1.),D,n
        n+=1
        rho=58-target
        if T>0:T*=target/rho
def check():
    rng=np.random.default_rng(50);mx=np.zeros(4);count=0
    for T in [-5,0,.11,.645,.65,.87,1.1,2.01,3.884,4.88,599/60-5]:
        for u in (False,True):
            ps=10**rng.uniform(-2.95,.116,100)
            refs=np.array([minkowski(T,p,u) for p in ps])
            a=trace(T,ps,u)[:,[0,1,2,7]]
            mx=np.maximum(mx,np.max(np.abs(a-refs),axis=0));count+=len(ps)
    print('Minkowski check',count,'max |dr,dt,dD,dn|',mx)
    assert max(mx)<1.e-6
    assert abs((Tstar+5*math.log(B))/B-Tstar)<1e-13
    for name in names:
        movie=here/(name+'.mp4')
        probe=[str(ff.with_name('ffprobe.exe')),'-v','error','-print_format','json','-show_entries','stream=codec_name,width,height,r_frame_rate,nb_frames,duration,pix_fmt',str(movie)]
        s=json.loads(subprocess.check_output(probe))['streams'][0]
        print(movie.name,movie.stat().st_size,s)
        assert (s['width'],s['height'],s['nb_frames'],s['r_frame_rate'],s['duration'])==(1920,1080,'600','60/1','10.000000')
        subprocess.run([str(ff),'-v','error','-xerror','-i',str(movie),'-vf',r"select=eq(n\,0)+eq(n\,300)+eq(n\,301)+eq(n\,599),scale=960:540",'-fps_mode','vfr','-q:v','2','-y',str(here/('audit'+str(names.index(name))+'-%d.jpg'))],check=True)
if __name__=='__main__':check()

