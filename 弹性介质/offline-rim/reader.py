"""Read results without solving again. Decode intrinsic chart labels and export fragments."""
from pathlib import Path
import argparse,json
import numpy as np
from storage import read_frame,fragments

def coordinates(q,g):
    r=np.hypot(q[:,0],q[:,1]);u=np.maximum(r-g['R'],0);d=np.hypot(u,q[:,2]);inside=d<g['a']
    s=np.sign(q[:,3])*(np.pi*g['h']/2+d-g['a'])
    s[inside]=g['h']*np.arctan2(q[inside,3],g['a']-d[inside])
    chart=np.where(inside,np.where(r<=g['R'],np.where(q[:,2]>=0,1,2),3),0)
    theta=np.arctan2(q[:,2],u);phi=np.arctan2(q[:,1],q[:,0])
    mouth=np.where(inside,-1,np.where(q[:,3]>=0,0,1))
    return dict(s=s,chart=chart,theta=theta,phi=phi,mouth=mouth)

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('file',type=Path);ap.add_argument('--frame',type=int,default=-1);ap.add_argument('--export',type=Path)
    a=ap.parse_args();x=read_frame(a.file,a.frame);labels,summary=fragments(a.file,a.frame)
    print(json.dumps(summary,ensure_ascii=False,indent=2))
    if a.export:
        if a.export.exists():raise FileExistsError(a.export)
        z=coordinates(x['q'],x['config']['geometry'])
        np.savez_compressed(a.export,time=x['time'],q=x['q'],v=x['v'],tets=x['tets'],fields=x['fields'],mass=x['mass'],fragment=labels,**z)

if __name__=='__main__':main()
