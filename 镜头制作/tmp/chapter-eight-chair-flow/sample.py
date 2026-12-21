from pathlib import Path
d=Path(__file__).parent
old=d.parent/'chapter-eight-chair'
s=(old/'flight.py').read_text(encoding='utf8')
s=s[:s.index('def camxy')]+'''R0=7.12
def before(k):
    eye=np.r_[dir2(f0)*mix(7.03,R0,smooth(k,0,release)),2.52-.28*smooth(k,0,29)+.20*smooth(k,29,release)]
    # Pull the feet clear under the front lip, then make a single sweep.
    home=dir2(start)*(5.86-8.35*.17)
    pull=home-dir2(start)*1.22*smooth(k,12,31)
    u=np.clip((k-26)/(release-26),0,1)
    # Quintic Bezier with an end tangent matching the first free chord.
    v=incoming*speeds[0]*(release-26)/60
    to=pull+(p0-pull)*(u**3*(10+u*(-15+6*u)))-v*u**3*(1-u)*(4-3*u)
    z=mix(half,h,smooth(k,22,release))-(up*(release-22)/60)*np.clip((k-22)/(release-22),0,1)**3*(1-np.clip((k-22)/(release-22),0,1))*(4-3*np.clip((k-22)/(release-22),0,1))
    a=start+turn(home,to)
    S=scale(a)
    A=axes(pose0-.93*smooth(u)+.76*(release-26)/60*u**3*(1-u)*(4-3*u),0.,0.)
    gap=z+S*np.min(verts@A[2])
    if k<32:z=max(z,z-gap);gap=max(0,gap)
    return eye, (np.r_[to,z],A,S,gap)
def get(k):
    if k<=release:
        eye,load=before(k);return eye,load,1.,77.06+k/60
    tau=(k-release)/60
    t=np.interp(tau,watch,T)
    phi=np.interp(tau,watch,ca)
    r=R0+1.02*smooth(k,57,105)-1.18*smooth(k,105,153)+1.14*smooth(k,153,198)-.73*smooth(k,215,322)
    z=2.44+2.60*smooth(k,57,234)
    eye=np.r_[dir2(phi)*r,z]
    return eye,location(t),exp(-K*(phi-f0)),77.06+release/60+t+max(0,(k-still)/30)
frame=np.arange(356)
def curve(k,v,sm=0):
    C=CubicSpline(k,v,bc_type="clamped")
    return C(np.clip(frame,k[0],k[-1]))
yaw=deg*curve([0,21,32,43,57,73,88,110,140,170,195,227,270,305,337],
             [.24392280301657746/deg,-10,-7,-1,22,36,26,-1,-53,-96,-134,-194,-276,-338,-365])
pitch=deg*curve([0,24,32,46,60,75,101,135,168,191,224,266,337],
               [.14358984364119254/deg,-10,-9,-.7,6.2,3.,-10.,-26,-25,-28,-39,-36,-28.63])
roll=-.024268206730219486*(1-smooth(frame,0,36))+deg*(-3.8*smooth(frame,36,67)+4.7*smooth(frame,67,122)-.9*smooth(frame,218,320))
fov=123-11*smooth(frame,0,55)+7*smooth(frame,90,260)
chart=CubicSpline(frame,np.array([yaw,pitch,roll,fov]).T)
''' + s[s.index('def snapshot'):]
s=s[:s.index('    remain=')]+'''    remain=1-smooth(k,release+5,release+36)
    load=smooth(k,12,24)*(1-smooth(k,release,release+10))
    w=.68*(smooth(k,35,release+3)-smooth(k,release+3,release+29))
    tool={'lift':smooth(k,0,21)*remain,'load':load,'kick':.52*smooth(k,release-3,release+2)*(1-smooth(k,release+2,release+18)),'swing':w,'dip':.24*w}
    phase='home' if k<12 else 'pull' if k<36 else 'held' if k<release else 'air' if gap>1e-5 else 'slide' if k<still else 'rest'
''' + s[s.index('    chair={'):]
s=s.replace('n=5 if 48<=k<=115 else 3 if 6<k<280 else 1','n=5 if 36<=k<=84 else 3 if 6<k<335 else 1')
s=s.replace('from scipy.ndimage import gaussian_filter1d\\n','')
(d/'flight.py').write_text(s,encoding='utf8')