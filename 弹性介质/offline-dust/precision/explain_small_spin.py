"""Size scaling and centered angular-momentum budget, using saved transfer maps."""
import json,pathlib
import mpmath as mp
from compute import constants,entry,evaluate
mp.mp.dps=40
HERE=pathlib.Path(__file__).resolve().parent
nodes,weights=mp.gauss_quadrature(16,'legendre')
results={}
for case in ['relativistic_center','si_center']:
    eps,v,g,L=constants(case)
    coeff=[[mp.mpf(a) for a in row] for row in json.loads((HERE/case/'transfer_coefficients.json').read_text())['coefficients']]
    def state(X,Z):
        x0,te=entry(X,Z,g)
        x,px,ps,elapsed=evaluate(coeff,x0)
        dt=4-te-elapsed
        return mp.matrix([x+px/g*dt,-L+ps/g*dt,px,ps])
    jac=mp.matrix(4,2)
    for k in range(4):
        jac[k,0]=mp.diff(lambda x:state(x,0)[k],0)
        jac[k,1]=mp.diff(lambda z:state(0,z)[k],0)
    leading=mp.fsum(jac[0,k]*jac[3,k]-jac[1,k]*jac[2,k] for k in range(2))/3
    rows=[]
    for H in map(mp.mpf,['.44','.22','.11','.055','.0275']):
        data=[];mean=mp.matrix([0,0,0,0])
        for i in range(16):
            for j in range(16):
                w=weights[i]*weights[j]/4;y=state(H*nodes[i],H*nodes[j]);data.append((w,y));mean+=w*y
        A=B=avabs=vr2=mp.mpf(0)
        for w,y in data:
            q=y-mean
            A+=w*q[0]*q[3];B+=w*q[1]*q[2]
            avabs+=w*abs(q[0]*q[3]-q[1]*q[2])
            vr2+=w*(q[2]**2+q[3]**2)/g**2
        boost=1/mp.sqrt(1-eps*(mean[2]**2+mean[3]**2)/g**2)
        rows.append(dict(halfwidth=str(H),L_lab=str(A-B),L_com=str(boost*(A-B)),cov_x_ps=str(A),cov_s_px=str(B),mean_abs_individual_spin=str(avabs),velocity_dispersion_rms=str(mp.sqrt(vr2)),linearized_L_lab=str(leading*H**2)))
    results[case]=dict(jacobian_at_center=[[str(jac[i,j]) for j in range(2)] for i in range(4)],leading_L_lab_per_H2=str(leading),sizes=rows)
(HERE/'small-spin-explanation.json').write_text(json.dumps(results,indent=2))
print(json.dumps(results,indent=2))
