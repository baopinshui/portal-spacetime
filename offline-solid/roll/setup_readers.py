from pathlib import Path
HERE=Path(__file__).resolve().parent
for label,src in [('rel',HERE.parent),('soft',HERE.parent/'si')]:
    s=(src/'reader.py').read_text(encoding='utf-8')
    s=s.replace("radius=geom['axis_distance']","radius=-1")
    start=s.index('def world_events(');end=s.index('\ndef surface_faces(',start)
    s=s[:start]+'''def world_events(tau,q,exit_center=(-3,0,0),entry_center=(3,0,0),spin=.25):
    """Exterior events; throat points have no external 3-D position.

    Equal chart times ARE equal exterior lab times for this axial roll.
    Preserved gluing reflects x at the entry and z at the exit.
    """
    q=np.asarray(q);out=np.full((*q.shape[:-1],4),np.nan)
    left=q[...,2]<=-ELL;right=q[...,2]>=ELL
    out[left,0]=tau;out[left,1:]=np.array(exit_center)+np.stack([q[left,0],q[left,1],.3-ELL-q[left,2]],-1)
    cc=np.cos(spin*tau);ss=np.sin(spin*tau);x,y,s=q[right].T
    out[right,0]=tau;out[right,1:]=np.array(entry_center)+np.stack([-cc*x-ss*y,-ss*x+cc*y,.3+s-ELL],-1)
    return out

'''+s[end:]
    (HERE/label/'reader.py').write_text(s,encoding='utf-8')
