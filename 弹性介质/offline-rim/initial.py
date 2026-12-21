"""Stress-free initial placements in flat exterior or intrinsic flat-face coordinates."""
import numpy as np

MODES = ('normal_face', 'exterior_radial', 'interior_radial')

def initial_state(reference, config):
    b,g = config['body'],config['geometry']
    mode=b.get('initial_mode','normal_face')
    if mode not in MODES:raise ValueError(f'Unknown initial_mode: {mode}')
    q=np.zeros((len(reference),4));v=np.zeros_like(q)
    q[:,:3]=reference;q[:,3]=g['h']
    if mode=='normal_face':
        q[:,0]+=b['center_x'];q[:,1]+=b['center_y']
        q[:,2]+=g['a']+b['front_clearance']+b['side']/2
        v[:,2]=-b['speed']
    elif mode=='exterior_radial':
        # At z=0 the outer boundary is r=R+a. The closest front point is on y=0.
        q[:,0]+=g['R']+g['a']+b['front_clearance']+b['side']/2
        v[:,0]=-b['speed']
    else:
        # The forward corners are clearance metres inside the circular face boundary.
        radius=g['R']-b['front_clearance'];half=b['side']/2
        if radius<=half:raise ValueError('Interior initial cube cannot fit within the disk')
        center=np.sqrt(radius**2-half**2)-half
        if center<half:raise ValueError('Interior radial preset requires a cube on the positive-x side')
        q[:,0]+=center
        s=reference[:,2];L=np.pi*g['h']/2;inside=np.abs(s)<L
        q[:,2]=np.where(inside,g['a']-g['h']*np.cos(s/g['h']),g['a']+np.abs(s)-L)
        q[:,3]=np.where(inside,g['h']*np.sin(s/g['h']),np.sign(s)*g['h'])
        v[:,0]=b['speed']
    return q,v
