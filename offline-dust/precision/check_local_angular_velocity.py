"""Independent finite-cube, exact Lorentz simultaneity check of local limit."""
import json,pathlib
import mpmath as mp
from compute import constants,entry,evaluate
from local_angular_velocity import local
mp.mp.dps=40
HERE=pathlib.Path(__file__).resolve().parent

def finite(coeff,case,X,side,n=16,delta=mp.mpf('.5')):
    eps,v,g,L=constants(case);node,weight=mp.gauss_quadrature(n,'legendre');h=side/2
    x0,t0=entry(X,0,g);xc,_,_,elapsed=evaluate(coeff,x0);t0+=elapsed;rc=mp.matrix([xc,L])
    data=[];P=mp.matrix([0,0])
    for i in range(n):
        for j in range(n):
            x0,te=entry(X+h*node[i],h*node[j],g)
            xx,px,ps,elapsed=evaluate(coeff,x0);p=mp.matrix([px,-ps]);r=mp.matrix([xx,L]);w=weight[i]*weight[j]/4
            data.append((w,r,p,te+elapsed));P+=w*p
    V=P/g;G=1/mp.sqrt(1-eps*(V.T*V)[0]);boost=mp.eye(2)+(G*G*eps/(G+1))*(V*V.T)
    transformed=[];Q=mp.matrix([0,0]);E=mp.mpf(0);latest=-mp.inf
    for w,r,p,t in data:
        dt=t-t0;r=r-rc
        te=G*(dt-eps*(V.T*r)[0]);latest=max(latest,te)
        rr=boost*r-G*V*dt
        pp=boost*p-G*g*V;ee=G*(g-eps*(V.T*p)[0])
        rr+=pp/ee*(delta-te)
        transformed.append((w,rr,pp,ee));Q+=w*ee*rr;E+=w*ee
    assert latest<delta
    Q/=E;J=mp.mpf(0);I=mp.mpf(0)
    for w,r,p,e in transformed:
        r=r-Q;J+=w*(r[1]*p[0]-r[0]*p[1]);I+=w*e*(r.T*r)[0]
    return J/I

out={}
for case in ['relativistic_center','si_center']:
    coeff=[[mp.mpf(x) for x in row] for row in json.loads((HERE/case/'transfer_coefficients.json').read_text())['coefficients']]
    rows=[]
    for x in map(mp.mpf,['-.33','0','.33']):
        r=local(coeff,case,x);lim=mp.mpf(r['C'])/(mp.mpf(r['D0'])+mp.mpf('.5')*mp.mpf(r['D1'])+mp.mpf('.25')*mp.mpf(r['D2']))
        f1=finite(coeff,case,x,mp.mpf('.11'));f2=finite(coeff,case,x,mp.mpf('.055'))
        f3=finite(coeff,case,x,mp.mpf('.055'),24)
        rows.append(dict(x=str(x),proper_time_after_center_exit='.5',limit=str(lim),side_011=str(f1),side_0055=str(f2),error_ratio=str(abs((f1-lim)/(f2-lim))),quadrature16_vs24=str(abs(f3-f2))))
    out[case]=rows
(HERE/'local-angular-velocity-check.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
