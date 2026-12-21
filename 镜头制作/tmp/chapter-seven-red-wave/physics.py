"""Free-ended axial bars. Solve the intact response independently of the renderer."""
import json
import os
from pathlib import Path

os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from gel_volume import solve

w=Path(__file__).resolve().parent
rows=json.loads((w/'expected.json').read_text('utf8'))
index=next(i for i,r in enumerate(rows) if r[0]==121766)
first,second=rows[index:index+2]
speed=.1 if '10cm/s' in first[2] else .5
count=second[1]-first[0]
ncell=512
length=.20
gel_rho,relaxed,branch,tau=1000.,12000.,18000.,.012
gel_c=np.sqrt((relaxed+branch)/gel_rho)
if speed==.1:
    # Burtai coarse sandstone C1, measured density, ultrasonic P speed
    # and Brazilian tensile strength. nu is the assumed dynamic Poisson ratio.
    rock_rho,vp,nu,rock_limit=2171.,1010.,.20,100000.
    rock_E=rock_rho*vp**2*(1+nu)*(1-2*nu)/(1-nu)
else:
    rock_rho,rock_E,rock_limit=1986.,468.e6,130000.
rock_c=np.sqrt(rock_E/rock_rho)
gel_scale=gel_rho*gel_c*speed/2
rock_scale=rock_rho*rock_c*speed/2
release=207
idx=np.arange(count)
# Each clock is displayed on its own panel. This equals 1.8 transit
# times per material over the first 121 frames after the release.
phase=np.maximum(idx-release,0)*1.8/121
gel_time=phase*length/gel_c
rock_time=phase*length/rock_c
z=(np.arange(ncell)+.5)/ncell

def gel(times,modes):
    n=np.arange(1,modes+1,2,dtype=float)
    k=n*np.pi/length
    # u=q*cos(kz), s=Q*sin(kz) in the Maxwell branch.
    A=np.zeros((len(n),3,3))
    A[:,0,1]=1; A[:,1,0]=-relaxed*k*k/gel_rho; A[:,1,2]=k/gel_rho
    A[:,2,1]=-branch*k; A[:,2,2]=-1/tau
    eig,P=np.linalg.eig(A)
    b=np.zeros((len(n),3)); b[:,1]=-2*speed*np.sin(n*np.pi/2)/(n*np.pi)
    weights=np.linalg.solve(P,b[...,None])[...,0]
    state=np.einsum('nij,ntj->tin',P,weights[:,None,:]*np.exp(times[None,:,None]*eig[:,None,:])).real
    # Integrate each Fourier mode across the actual displayed strip.
    box=np.sinc(n/(2*ncell))
    angle=n[:,None]*np.pi*z
    v=speed*.5+(state[:,1]*box)@np.cos(angle)
    s=((-relaxed*k*state[:,0]+state[:,2])*box)@np.sin(angle)
    v[times==0]=speed*(z>=.5);s[times==0]=0
    return v,s

def primitive(x):
    # Integral of the even, period-2 continuation of the upper-half step.
    period=np.floor(x/2)
    r=x-2*period
    return period+np.clip(r-.5,0,1)

def cell_step(x):
    h=.5/ncell
    return (primitive(x+h)-primitive(x-h))*ncell

def rock():
    up=cell_step(z[None,:]+phase[:,None]); down=cell_step(z[None,:]-phase[:,None])
    return speed*(up+down)/2,rock_scale*(up-down)

def run():
    v,s=gel(gel_time,2047)
    test=gel(gel_time[[release+4,release+35,release+98]],4095)
    assert np.mean(abs(test[0]-v[[release+4,release+35,release+98]]))/speed<.001
    rv,rs=rock()
    assert np.allclose(v.mean(axis=1),speed/2) and np.allclose(rv.mean(axis=1),speed/2)
    assert np.allclose(rs[release],0) and np.isclose(rs.max(),rock_scale)
    assert rock_scale>rock_limit
    # Store a separate, localized flash envelope for each material coordinate.
    above=rs>rock_limit
    onset=np.where(above.any(axis=0),above.argmax(axis=0),-9999)
    age=np.arange(count)[:,None]-onset
    flash=np.where((age>=0)&(age<21),np.cos(np.pi*age/21)**2,0)*above
    tex=np.zeros((count,2,ncell,4),dtype=np.uint8)
    for channel,field in enumerate([v/speed,abs(s)/gel_scale,rv/speed,abs(rs)/rock_scale]):
        tex[:,0,:,channel]=np.rint(np.clip(field,0,1)*255).astype('uint8')
    tex[:,1,:,0]=np.rint(flash*255)
    tex.tofile(w/'fields.bin')
    replay=402
    volume=solve(w,count-replay,length,gel_rho,relaxed+branch,relaxed,tau,speed)
    config=dict(count=count,ncell=ncell,release=release,speed=speed,gelScale=gel_scale,rockScale=rock_scale,
                rockLimit=rock_limit,length=length,gelC=gel_c,rockC=rock_c,gelE0=relaxed+branch,gelEinf=relaxed,
                tau=tau,rockE=rock_E,rockRho=rock_rho,gelTime=gel_time.tolist(),rockTime=rock_time.tolist(),
                volume=volume,replay=replay,breakFrame=second[0]-first[0]+194)
    (w/'physics.json').write_text(json.dumps(config,separators=(',',':')),'utf8')
    print(f'{count} frames, {speed} m/s; gel peak scale {gel_scale:.3f} Pa; sandstone {rock_scale/1e6:.6f} MPa vs {rock_limit/1e6:.3f} MPa')

if __name__=='__main__':run()
