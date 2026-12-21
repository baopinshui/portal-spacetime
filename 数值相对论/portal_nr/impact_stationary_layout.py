"""Contact sectors prepared directly on the stationary atlas anchor s=0.

The fitted traces are wider than the short incident windows. They still
end at material cuts. The rest of the rim has its elastic volume in the
parent, but no swept contact surface. This layout does not license a
continuation of hard contact beyond either trace.
"""
from dataclasses import replace
import math
import numpy as np

if __package__:
    from . import launch_joint as launch,impact_expand as ex,impact_mesh as grid
    from .impact_bridge_slicing_audit import exterior_bound
else:
    import launch_joint as launch,impact_expand as ex,impact_mesh as grid
    from impact_bridge_slicing_audit import exterior_bound


PARENT=(10,48,14,9)


def meshes(*,macro=False):
    """Exterior, throat. Preserve the two initial stagger offsets in metres."""
    if macro:
        shared=dict(layers=5,depth=.001,normal_widths=(.001,.0014,.0019,.0026,.0033),
                    normal_scheme='sbp4',integrate_weight=True,
                    surface_quadrature=True,normal_inertia=True)
        outer=grid.Mesh(pitch=.012,positive=17,negative=2,stagger=.00075/.012,dx=.015,**shared)
        center=grid.Mesh(pitch=.006,positive=16,negative=26,tangent=.035,dx=.0125,
                         wall=6,wall_spacing=.0036,angle=math.radians(8.),
                         inclination=math.atan(5./3.),radial_power=1.235,
                         stagger=.0003/.035,**shared)
        prefix=replace(center,layers=4,normal_widths=center.normal_widths[:4])
        return outer,replace(grid.grade_tail(prefix,.25,3.),layers=5,meridian_floor=.25)
    h=.0006
    width=tuple(h*x for x in (1.,1.15,1.4,1.75,2.1,2.5,3.,3.5,4.))
    shared=dict(layers=len(width),depth=h,normal_widths=width,integrate_weight=True,
                normal_scheme='sbp4',surface_quadrature=True,normal_inertia=True)
    outer=grid.Mesh(pitch=.0075,positive=30,negative=4,dx=.012,
                    stagger=.00075/.0075,**shared)
    central=grid.Mesh(pitch=.0036,positive=26,negative=45,tangent=.021,dx=.009,
                    wall=12,wall_spacing=.0018,angle=math.radians(8.),
                    inclination=math.atan(5./3.),radial_power=1.235,
                    stagger=.0003/.021,**shared)
    # Start the bounded meridian beyond the common four finest layers.
    # Keep the first wall columns, surface, and their original widths.
    prefix=replace(central,layers=4,normal_widths=width[:4])
    central=replace(grid.grade_tail(prefix,.24,3.),layers=len(width),meridian_floor=.25)
    return outer,central


def _box(p,m):
    low,high,sag=ex._footprint(p,m,0.,0.)
    center=np.array([0.,math.sqrt((p.R-p.b*.5)*(p.R+p.b*.5)),0.])
    begin,end=ex._span(low,high,center,m.dx,3.)
    shape=end-begin+1
    lo,hi=center+begin*m.dx,center+end*m.dx
    ex._geometry(p,m,lo,hi,sag,0.)
    budget=ex._memory(m,shape,2**60,None)
    # Earliest geometric contact with one projected rim coordinate at
    # this cut and the opposite one at zero. This cold diagnostic is
    # neither the actual time of impact nor a continuation guarantee.
    P=float(m.radius(m.positive))
    sagP=P*P/(p.a+math.sqrt((p.a-P)*(p.a+P)))
    k=1. if m.tangent else p.gamma
    info=dict(origin=lo.tolist(),high=hi.tolist(),shape=shape.tolist(),
              pitch=m.pitch,dx=m.dx,material=list(m.shape),cap=P,
              wall=float(m.wall_reach(m.wall)),depth=float(m.reach(m.layers)),
              support=[low.tolist(),high.tolist()],cold_cut_s=sagP/(2.*p.gamma*p.v*k),
              donor_margin=float(min(min(low-lo),min(hi-high))/m.dx),
              host_estimate=budget['host_bytes'],phase_cells=budget['phase_cells'])
    if m.tangent:
        info.update(symmetric_y=math.sqrt(P*(2.*p.R+P)),
                    y_usable=(m.negative-.5*m.stagger)*m.tangent,
                    isolation=math.sqrt(.75)*p.R-hi[1]-(p.a/p.v)/(
                        1.-p.v/(1.+math.sqrt((1.-p.v)*(1.+p.v)))))
        if info['isolation']<=0.:raise ValueError('central anchor not isolated')
    return info


def plan(*,macro=False,width=None,parent=PARENT):
    """Geometry and coarse work estimates, without constructing 3-D fields."""
    atlas=launch.sl.at.Atlas()
    outer,central=meshes(macro=macro)
    a,b=_box(atlas.pair,outer),_box(atlas.throat,central)
    boxes=[(atlas.pair,outer,atlas.pair.gamma,a),(atlas.throat,central,1.,b)]
    core=b['high'][2]+.003
    if width is None:width=.020 if macro else .012
    atlas=launch.sl.at.Atlas(core=core,shoulder=core+width)
    clock=launch.sl.Slicing(atlas,b['high'][1]+.010,a['origin'][1]-.010,.20,True)
    gap=float(launch.ext.mapping.W(launch.cs.bg.bridge.Rim(slicing=clock),0.))
    shoulder=atlas.pair.a-atlas.pair.gamma*a['high'][2]-atlas.shoulder
    margin=float(exterior_bound(clock))
    if not (gap>core and shoulder>0. and margin>0.):
        raise ValueError('the fitted sectors leave the simultaneous transport chart')
    # Hermite interpolation needs the next axial parent plane at the
    # same event, beyond the last child face, including exact coincidences.
    step=2.*atlas.pair.a/parent[0]
    next_plane=step*(1+math.floor(b['high'][2]/step))
    if 2.*gap-atlas.shoulder<next_plane:
        raise ValueError('central interpolation would require a retimed halo')
    report=dict(s=0.,parent=list(parent),central=b,outer=a,core=core,macro=macro,width=width,
                inner=clock.inner,outer_plateau=clock.outer,transport_margin=gap-core,
                exterior_shoulder_margin=shoulder,exterior_clock_bound=margin,
                contact_host_estimate=a['host_estimate']+b['host_estimate'])
    return clock,boxes,report


def initial(*,heat_rate=.25,heat_length=.0004,macro=False,width=None,parent=PARENT):
    """Return a cold anchor bundle. Use Evolution(bundle,flow='transport')."""
    clock,boxes,_=plan(macro=macro,width=width,parent=parent)
    n,nz,guard,layers=parent
    cs=launch.cs
    g=cs.bg.Collar(cs.bg.bridge.Rim(slicing=clock),n=n,nz=nz,guard=guard,s=0.)
    d=cs.central.Disk(g,layers=layers)
    e=launch.ext.Exterior(g,d)
    children=[]
    for p,m,_,b in boxes:
        c=cs.impact_solver.Collision(p,m,origin=b['origin'],shape=b['shape'],compatible=True,
                                     commuting=True,analytic=True,bonds=True,mixed=True,
                                     thermal=True,heat_rate=heat_rate,heat_length=heat_length)
        info=ex.enclosure.certificate(c,0.)
        if not info['valid']:raise ValueError('invalid anchor: '+', '.join(info['reasons']))
        children.append(c)
    return cs.Bundle(g,children,disk=d,exterior=e,feedback=True)
