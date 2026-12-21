"""Worldlines, rest triads and proper clocks for the native v3.3 shot."""
from pathlib import Path
import numpy as np
from scipy.integrate import cumulative_trapezoid
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import Rotation
from scipy.special import ellipeinc

folder = Path(__file__).resolve().parent
centers = np.array([[-3.560881, -.12, 2.228166], [6.65, -.12, -2.75]])
yaw_b = -.38
radius = 2.53
right = np.array([np.cos(yaw_b), 0., -np.sin(yaw_b)])
hinges = centers + radius*right
rail = np.array([np.sin(yaw_b), 0., np.cos(yaw_b)])
old_rate = .30 / 1.72
rail_rate = old_rate * 2.22 / 1.78
rate = .074

def smooth(t, a, b):
    u = np.clip((t-a)/(b-a), 0, 1)
    return u**4 * (35 + u*(-84 + u*(70-20*u)))

def motion(i, t):
    # Affine rest tails, well outside the exposure and its past light cones.
    q = 46 + cumulative_trapezoid(smooth(t, 16, 46)*(1-smooth(t, 276, 307)), t, initial=0)
    q += 60 - q[np.argmin(abs(t-60))]
    s = smooth(q, 130, 163)
    theta = rate*(q-158)+.10
    # A and B have opposite local normals. The hinges sit on the same
    # visible side of the two openings and are fixed in the lab frame.
    rot = Rotation.from_euler('y',theta)
    target = hinges[i] - radius*rot.apply(right)
    final_yaw = yaw_b if i else yaw_b + np.pi + 4*2*np.pi
    if i:
        old_yaw = np.full_like(q,yaw_b)
        x = centers[i] - 1.92*np.cos(rail_rate*q)[:,None]*rail
    else:
        old_yaw = old_rate*q
        x = np.array([-3.560881,-.38,2.228166]) + 1.72*np.column_stack((np.cos(old_yaw),0*q,-np.sin(old_yaw)))
    p = x + s[:,None]*(target-x)
    yaw = old_yaw + s*(final_yaw+theta-old_yaw)
    r = Rotation.from_euler('y',yaw)
    return p,r.as_matrix().transpose(0,2,1)

def build(i):
    t = np.linspace(14,310,29601)
    p,basis = motion(i,t)
    dp = CubicSpline(t,p).derivative()(t)
    dp[(t<16)|(t>307)]=0
    speed = np.linalg.norm(dp,axis=1)
    g = 1/np.sqrt(1-speed**2)
    tau = cumulative_trapezoid(1/g,t,initial=0)
    ref = np.argmin(abs(t-100))
    tau += (ellipeinc(rail_rate*t[ref],(1.92*rail_rate)**2)/rail_rate if i else t[ref]*np.sqrt(1-.3**2))-tau[ref]
    ve = np.einsum('nji,ni->nj',basis,dp)
    e = np.concatenate(((g[:,None]*ve)[:,:,None],basis+(g*g/(1+g))[:,None,None]*ve[:,:,None]*dp[:,None,:]),axis=2)
    u = np.column_stack((g,g[:,None]*dp))
    f = np.concatenate((u[:,None,:],e),axis=1)
    df = CubicSpline(t,f).derivative()(t)*g[:,None,None]
    def md(a,b):
        return np.sum(a*b,axis=-1)-2*a[...,0]*b[...,0]
    acc = md(e,df[:,0:1])
    spin = np.column_stack([md(e[:,(j+2)%3],df[:,1+(j+1)%3]) for j in range(3)])
    for v in (acc,spin):
        v[(t<16)|(t>307)]=0
    cert = 2.27*(np.linalg.norm(acc,axis=1)+np.linalg.norm(spin,axis=1))
    assert max(cert)<.99, (i,max(cert),t[np.argmax(cert)])
    count = int(np.ceil((tau[-1]-tau[0])/.075))+1
    samples = np.linspace(tau[0],tau[-1],count)
    values = np.column_stack((t,p,f.reshape(len(t),16),acc,spin))
    cubic = CubicSpline(tau,values)
    table = np.column_stack((samples,cubic(samples),cubic(samples,1)[:,20:26]))
    table.astype('<f8').tofile(folder/f'mouth-{i}.bin')
    print(i, count, 'max beta', round(max(speed),4),'rim bound',round(max(cert),4), flush=True)
    return t,p,acc,spin

if __name__=='__main__':
    t,a,ca,wa=build(0)
    _,b,cb,wb=build(1)
    matched=(t>164)&(t<275)
    assert np.max(abs((b-a)[matched]-(centers[1]-centers[0])))<1e-12
    for x,y in ((ca,cb),(wa,wb)):
        assert np.max(abs((x*np.array([-1,1,-1])-y)[matched]))<3e-8
    for i,p in enumerate((a,b)):
        _,triad=motion(i,t)
        np.testing.assert_allclose(triad[:,1],np.broadcast_to([0,1,0],(len(t),3)),atol=1e-12)
        offset=(1 if i else -1)*radius*triad[matched,0,:]
        assert np.max(abs(p[matched]+offset-hinges[i]))<1e-12
    print('Vertical hinge lines through',hinges.tolist(),'; hinge radius',radius,'; gap from outer rim',radius-2.27)
