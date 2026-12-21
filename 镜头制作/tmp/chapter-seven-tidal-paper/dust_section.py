"""The two one-sided signed normal velocities in the zero-thickness solver's (x,s) chart."""
import json
from math import sqrt,isclose
from pathlib import Path

w=Path(__file__).resolve().parent
results=Path('E:/传送门计算结果')
cfg=json.loads((results/'零厚翻转正式分辨率-20261128/soft_center/config.json').read_text('utf8'))
V=cfg['mouth_speed_m_s'];D=cfg['axis_distance_m'];c=cfg['c_m_s'];width=cfg['cube_width_m']
assert cfg['thickness_m']==cfg['center_offset_m']==0
gamma=1/sqrt(1-(V/c)**2)
omega=V/D
# At the moving face s=0, ADM lapse N=1-V*omega*gamma²*x/c² and
# shift beta_s=omega*gamma²*x. Incident tetrad momentum p_s=-gamma*V.
# The x-dependent terms cancel in H=N*c²*gamma-beta_s*p_s.
# Removing the rest energy analytically avoids subtracting c² from H.
kinetic=gamma*gamma*V*V/(gamma+1)
outward_speed=sqrt(kinetic*(2+kinetic/c**2))/(1+kinetic/c**2)
assert isclose(outward_speed,V,rel_tol=2e-15)
def samples(crossing_angle):
    # Initially static square. The intersection with the rotating entrance at
    # angle theta has D+x=(D+X)/cos(theta), X measured on the stationary body.
    # Clip to the two Z faces as well when the sweep enters/leaves at a corner.
    from math import cos,sin
    co,si=cos(crossing_angle),sin(crossing_angle)
    lo,hi=(D-width/2)/co,(D+width/2)/co
    if si: hi=min(hi,width/(2*abs(si)))
    assert 0<lo<hi
    row=[]
    for i in range(11):
        u=i/10
        # The glued exit A reverses the transverse x coordinate when viewed
        # from its own exterior. Positive plot normal is out of A, i.e. -s.
        r=hi+(lo-hi)*u
        before=omega*r
        row.append(dict(u=u,x=r-D,out=outward_speed,change=outward_speed-before))
    return row
if __name__=='__main__':
    # Use the same moving cross-section for the dust outline and its arrows.
    # Stay within the two vertical sides of the square throughout the excerpt.
    angles=[(-.09+.17*i/833) for i in range(834)]
    records=[samples(t) for t in angles]
    (w/'section.json').write_text(json.dumps({'width':width,'D':D,'V':V,'angles':angles,'rows':records},separators=(',',':')),'utf8')
