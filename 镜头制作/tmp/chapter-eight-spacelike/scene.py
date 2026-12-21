from pathlib import Path
import math,json
from scipy.optimize import brentq
from functools import lru_cache
from math import sin,cos,atan,pi,radians,degrees
d=Path(__file__).resolve().parent
previous=d.parent/'chapter-eight-chair-flow'
N=582
begin=18
finish=63
def build():
    s=(previous/'take.html').read_text('utf8')
    # Continuous change of the initial time component in the local rest frame.
    # Pure spacelike is pt=0. Keep the original straight-ray path for null.
    def rep(a,b):
        nonlocal s
        assert s.count(a)==1,(a,s.count(a))
        s=s.replace(a,b)
    rep('uniform float focal, quality, roomTime, invC, freqScale, observerScale;', 'uniform float focal, quality, roomTime, invC, freqScale, observerScale, restTime, tintWeight;')
    rep('float t=spacelike?0.:-1.;','float t=spacelike?restTime:-1.;')
    rep('return curved(x,v*inv,proj*inv);','return curved(x,v*inv,(proj+gamma*t)*inv);')
    rep('if(freqScale>0.)c=shiftRGB(c,receivedRatio(dir));','if(freqScale>0.)c=mix(c,shiftRGB(c,receivedRatio(dir)),tintWeight);')
    rep("'freqScale','observerScale'", "'freqScale','restTime','tintWeight','observerScale'")
    rep(' gl.uniform1f(loc.freqScale,o.shift===1', ''' gl.uniform1f(loc.restTime,o.restTime??0);
 gl.uniform1f(loc.tintWeight,o.tintWeight??1);
 gl.uniform1f(loc.freqScale,o.shift===1''')
    rep('return {eye,basis,p,scale,time,c,quality,shift,hfov,spacelike,desk,transform:T,labels:params.labels??true,','return {eye,basis,p,scale,time,c,quality,shift,hfov,spacelike,restTime:params.restTime,tintWeight:params.tintWeight,desk,transform:T,labels:params.labels??true,')
    (d/'take.html').write_text(s,encoding='utf8')
def smooth(k,a,b):
    x=min(1,max(0,(k-a)/(b-a)))
    return x**3*(10+x*(-15+6*x))
def axes(y,p):
    return [sin(y),-cos(y),0,-sin(p)*cos(y),-sin(p)*sin(y),cos(p),cos(p)*cos(y),cos(p)*sin(y),sin(p)]
@lru_cache(None)
def middle_bearing(r):
    # In the horizontal plane, outside the pillar, w=z**(1-iK)/(1-iK)
    # maps a ray to a line. At tangency its impact parameter contains
    # exp(K*theta), so the two silhouettes are slightly asymmetric.
    K=math.log(2)/(2*pi)
    def grazing(sign):
        def residual(alpha):
            theta=sign*pi/2+alpha-K*math.log(r)
            return sin(alpha-atan(K))+sign*math.exp(K*theta)/(r*math.hypot(1,K))
        return brentq(residual,-.3,.5)
    return .5*(grazing(1)+grazing(-1))
def camera(last,k):
    a=math.atan2(last['eye'][1],last['eye'][0])
    yaw0=math.atan2(last['basis'][7],last['basis'][6])
    pitch0=math.asin(last['basis'][8])
    target=a+pi+middle_bearing(math.hypot(*last['eye'][:2]))
    pan=.84*smooth(k,37,318)+.16*smooth(k,157,524)
    tilt=.84*smooth(k,32,311)+.16*smooth(k,165,511)
    dip=.65*smooth(k,9,267)+.35*smooth(k,112,485)
    yaw=yaw0+pan*(target-yaw0)
    pitch=pitch0*(1-tilt)
    eye=last['eye'][:2]+[last['eye'][2]-.99*dip]
    # d t_room / d tau = gamma * scale, with static observers.
    clock=last['time']+(k+1)*last['scale']/60
    v=smooth(k,begin,finish)
    return dict(eye=eye,basis=axes(yaw,pitch),hfov=last['hfov'],scale=last['scale'],time=clock,
                chair=last['chair'],c=299792458,spacelike=k>=begin,restTime=v-1,
                shift=k<begin,clockShift=True,tintWeight=1-smooth(k,0,begin),quality=.55)
if __name__=='__main__':
    build()
    last=json.loads((previous/'flight.json').read_text())[-1][0]
    poses=[camera(last,k) for k in range(N)]
    (d/'poses.json').write_text(json.dumps(poses,separators=(',',':')))
    print(poses[-1])