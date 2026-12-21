import json,time,pathlib,hashlib
import numpy as np,h5py
import mpmath as mp
from scipy.special import roots_legendre
from transfer import solve_mp,flow,energy
HERE=pathlib.Path(__file__).resolve().parent
mp.mp.dps=40

def constants(case):
    eps=mp.mpf(1) if case=='relativistic_center' else 1/mp.mpf(299792458)**2
    v=mp.mpf('.4');g=1/mp.sqrt(1-eps*v*v);L=mp.pi*mp.mpf('.12')/2
    return eps,v,g,L

def coefficients(values):
    N=len(values)-1
    out=[]
    for k in range(N+1):
        row=[]
        for j in range(4):
            a=2*mp.fsum([(mp.mpf('.5') if i in (0,N) else 1)*values[i][j]*mp.cos(mp.pi*k*i/N) for i in range(N+1)])/N
            row.append(a/2 if k in (0,N) else a)
        out.append(row)
    return out

def evaluate(coeff,x):
    t=2*x;out=[]
    for j in range(4):
        b1=mp.mpf(0);b2=mp.mpf(0)
        for row in coeff[:0:-1]:
            b=2*t*b1-b2+row[j];b2=b1;b1=b
        out.append(t*b1-b2+coeff[0][j])
    return out

def entry(X,Z,g):
    r=mp.sqrt((3+X)**2+Z*Z)
    x=mp.sqrt(r*r-(g*mp.mpf('.3'))**2)-3
    tau=(-mp.atan2(Z,3+X)-mp.asin(g*mp.mpf('.3')/r))/(g*mp.mpf('.4')/3)
    return x,tau

def angular(coeff,case,n=128,gauss=False):
    eps,v,g,L=constants(case)
    if gauss:
        # Gauss nodes are recomputed in arbitrary precision, not float64 roots.
        nodes,weights=mp.gauss_quadrature(n,'legendre')
        axis=[nodes[i]*mp.mpf('.44') for i in range(n)]
        weights=[weights[i]/2 for i in range(n)]
    else:
        axis=[mp.mpf('.44')*(2*mp.mpf(i)/n-1) for i in range(n+1)]
        weights=[mp.mpf('.5')/n if i in (0,n) else mp.mpf(1)/n for i in range(n+1)]
    P=[mp.mpf(0),mp.mpf(0)];Q=[mp.mpf(0),mp.mpf(0)];J=mp.mpf(0)
    for iz,Z in enumerate(axis):
        for ix,X in enumerate(axis):
            weight=weights[ix]*weights[iz];x0,te=entry(X,Z,g)
            x,px,ps,elapsed=evaluate(coeff,x0);texit=te+elapsed
            qx=x-px/g*texit;qs=-L-ps/g*texit
            P[0]+=weight*px;P[1]+=weight*ps
            Q[0]+=weight*qx;Q[1]+=weight*qs
            J+=weight*(x*ps+L*px)
    lab=J-(Q[0]*P[1]-Q[1]*P[0]);Vc=[p/g for p in P]
    boost=1/mp.sqrt(1-eps*mp.fsum(x*x for x in Vc))
    return dict(L_lab_per_rest_mass=mp.nstr(lab,35),L_com_per_rest_mass=mp.nstr(boost*lab,35),
                mean_velocity_world=[mp.nstr(Vc[0],35),'0',mp.nstr(-Vc[1],35)],
                quadrature=('Gauss-Legendre '+str(n)+' per axis' if gauss else 'original trapezoid '+str(n+1)+' per axis'))

def main():
    start=time.perf_counter();results=[]
    for case in ['relativistic_center','si_center']:
        begin=time.perf_counter();dest=HERE/case;dest.mkdir(exist_ok=True)
        eps,v,g,L=constants(case);N=32;rows=[];maxH=mp.mpf(0);H0=v*v*g*g/(g+1)
        for i in range(N+1):
            p=dest/f'node_{i:02d}.json'
            if p.exists():
                d=json.loads(p.read_text());rows.append([mp.mpf(x) for x in d['final']]);maxH=max(maxH,mp.mpf(d['max_energy_error']));continue
            x=mp.cos(mp.pi*i/N)/2;sol=solve_mp(x,eps,'1e-25',20)
            profile=[];err=mp.mpf(0)
            for j in range(21):
                z=mp.mpf(j)/20;y=sol(z);e=abs(energy(z,y,eps,mp)-H0);err=max(err,e)
                profile.append(dict(z=str(z),state=[mp.nstr(a,40) for a in y],energy_error=mp.nstr(e,12)))
            d=dict(x=mp.nstr(x,40),final=profile[-1]['state'],profile=profile,max_energy_error=mp.nstr(err,20))
            p.write_text(json.dumps(d,indent=2));rows.append(y);maxH=max(maxH,err)
            print(case,'template',i+1,'/',N+1,'elapsed',round(time.perf_counter()-start,1),flush=True)
        coeff=coefficients(rows);half=coefficients(rows[::2])
        interp=max(abs(a-b) for k in range(101) for a,b in zip(evaluate(coeff,mp.mpf(k)/100- mp.mpf('.5')),evaluate(half,mp.mpf(k)/100-mp.mpf('.5'))))
        (dest/'transfer_coefficients.json').write_text(json.dumps(dict(dps=40,tolerance='1e-25',degree=32,domain=['-.5','.5'],coefficients=[[mp.nstr(v,40) for v in row] for row in coeff]),indent=2))
        result=dict(case=case,main_dps=40,local_taylor_tolerance='1e-25',max_template_energy_error=mp.nstr(maxH,20),
                    degree16_vs32_max_state_difference=mp.nstr(interp,20),original_grid=angular(coeff,case),
                    gauss16=angular(coeff,case,16,True),gauss24=angular(coeff,case,24,True),
                    seconds=time.perf_counter()-begin)
        (dest/'summary.json').write_text(json.dumps(result,indent=2));results.append(result)
        print('COMPLETE',json.dumps(result),flush=True)
    (HERE/'summary.json').write_text(json.dumps(dict(cases=results,seconds=time.perf_counter()-start),indent=2))

if __name__=='__main__':main()
