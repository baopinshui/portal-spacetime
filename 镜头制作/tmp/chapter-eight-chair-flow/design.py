from pathlib import Path
d=Path(__file__).parent
old=d.parent/'chapter-eight-chair'
s=(old/'trajectory.py').read_text(encoding='utf8')
s=s.replace('release=70','release=57').replace('still=316','still=337').replace('E=.84','E=.97').replace('h=2.78','h=2.56').replace('up=1.86','up=1.1')
s=s[:s.index('# Piecewise')]+'''# Camera angle has a steady middle section in observer time. Clock and
# scale are integrated on the same samples used to place the camera.
watch=np.linspace(0,(still-release)/60,2801)
frameoffset=watch*60
ramp=17
brake=30
rate=smooth(frameoffset,0,ramp)*(1-smooth(frameoffset,still-release-brake,still-release))
rate*=1.0-.14*(2*frameoffset/(still-release)-1)
def cumulative(x,w):
    return np.r_[0,np.cumsum(np.diff(w)*(x[1:]+x[:-1])*.5)]
angleRun=cumulative(rate,watch)
ca=f0-2*pi*angleRun/angleRun[-1]
T=cumulative(np.exp(K*(ca-f0)),watch)
total=T[-1]
# The legs skim on the first bounces; after the second wall strike the
# feet engage the floor. No azimuthal Weyl force is applied.
def solve(friction):
    acc=[.07*g,.07*g,friction*g]
    begin=0
    for _ in range(7):
        speeds=[0.]
        for j in range(2,-1,-1):
            dist=L[j]-np.clip(begin-sum(L[:j]),0,L[j])
            speeds.insert(0,sqrt((speeds[0]/E)**2+2*acc[j]*dist))
        times=[0.];dl=[]
        for i,length in enumerate(L):
            free=np.clip(begin-sum(L[:i]),0,length)
            dt=free/speeds[i]
            times.append(times[-1]+dt+(speeds[i]-speeds[i+1]/E)/acc[i])
            dl.append(dt)
        def path(t):
            i=min(np.searchsorted(times[1:],t,side='right'),2)
            p,v,l,a,b,r=legs[i];dt=min(t,times[-1])-times[i]
            s=speeds[i]*dt-acc[i]*.5*max(0,dt-dl[i])**2
            return p+s*v,a+turn(p,p+s*v)
        hit=brentq(lambda t:h+up*t-g*.5*t*t-half*scale(path(t)[1]),.20,1.4)
        begin=sum(min(L[j],max(0,hit-times[j])*speeds[j]) for j in range(3))
    return times,speeds,path,hit
'''+s[s.index('def attitude'):]
s=s.replace('global legs,L,p0,incoming,mu,watch,T,path,times,speeds,ca,hit,total,wall','global legs,L,p0,incoming,mu,path,times,speeds,hit,wall')
s=s.replace('mu=brentq(lambda f:solve(f)[0][-1]-(still-release)/60,.20,1.2)','mu=brentq(lambda f:solve(f)[0][-1]-total,.16,2.3)').replace('watch,T,path,times,speeds,ca,hit=solve(mu,report)','times,speeds,path,hit=solve(mu)').replace('    total=times[-1]','    if report:print("duration",total, "hits",times,"v",speeds,"mu",mu)')
s=s.replace('    u=t/total\n','').replace('spin=pose0-.93+1.26*min(t,hit)+.51*(1-exp(-2*max(t-hit,0)))','spin=pose0-.93-.76*min(t,hit)-.39*(1-exp(-1.95*max(t-hit,0)))').replace('amp=[.22,.34,.28,.19]','amp=[.20,.29,.25]').replace('[.55,1.19,1.36,.91]','[.44,1.32,1.19]').replace('[.27,.33,.25]','[.27,.33]')
(d/'trajectory.py').write_text(s,encoding='utf8')