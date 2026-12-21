"""Check the actual compressed v7 field near the v6 clock event."""
import argparse,json
from pathlib import Path
import numpy as np
if __package__:from .atlas_replay import Spacetime
else:from atlas_replay import Spacetime


def check(archives,span,step=None):
    with Spacetime(archives,capacity=32) as st:
        rd=st.reader
        j=rd.last if step is None else step
        start=max(rd.first,j-span)
        if j<=start:raise ValueError('expected at least one interval')
        info=rd.info_at(j)
        h=info['h_m']
        _,dx,dy,dz=info['spacing']
        a=np.array([.5*dx,-33*dy,84*dz])
        lo=rd.time_at(start)
        hi=rd.time_at(j)
        knots=np.array([rd.time_at(k) for k in range(start,j+1)])
        jj=np.sort(np.r_[knots,.5*(knots[:-1]+knots[1:])])
        jet=np.stack([st.at(t,*a) for t in jj])
        if not np.isfinite(jet).all():raise ValueError('nonfinite metric jet')
        g=jet[:,0]
        alpha2=-1./np.linalg.inv(g)[:,0,0]
        eigen=np.linalg.eigvalsh(g[:,1:,1:])[:,0]
        if min(alpha2.min(),eigen.min())<=0.:raise ValueError('non-spacelike slice')
        seam=0.
        for i,t in enumerate(knots[1:-1],1):
            for side in (lo,hi):
                seam=max(seam,float(abs(st.at(np.nextafter(t,side),*a)-jet[2*i]).max()))
        output=dict(first=start,last=j,t=[lo*h,hi*h],xyz=a.tolist(),
                    lapse2_min=float(alpha2.min()),gamma_min=float(eigen.min()),
                    knot_jet_max_difference=seam,ray=[])
        for sub in (2,4):
            ray=st.backtrace(hi,a,(.7,.45,.1),until=lo,substeps=sub,observer='normal')
            error=abs(ray.null)/ray.frequency**2
            if not np.isfinite(error).all() or not np.all(ray.frequency>0):
                raise ValueError('invalid frequency or shell residual')
            output['ray'].append(dict(substeps=sub,max_relative_null=float(error.max()),
                  frequency=float(ray.frequency[-1]),xyz=ray.xyz[-1].tolist()))
        low,high=output['ray']
        output['position_difference']=float(np.linalg.norm(np.subtract(high['xyz'],low['xyz'])))
        output['frequency_difference']=abs(high['frequency']-low['frequency'])
        return output


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('archives',type=Path,nargs='+')
    cli.add_argument('--span',type=int,default=8)
    cli.add_argument('--step',type=int)
    args=cli.parse_args()
    print(json.dumps(check(args.archives,args.span,args.step),indent=2))
