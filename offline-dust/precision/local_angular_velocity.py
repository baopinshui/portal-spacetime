"""Infinitesimal initial material cubes centered at (x,0,0).

Outgoing inertial worldlines are compared on the center particle's rest-frame
simultaneity plane. Proper time zero is that center particle's exit event.
Angular velocity is the least-squares rigid fit, not half the fluid vorticity.
"""
import pathlib,json
import mpmath as mp
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from compute import constants,entry,evaluate
mp.mp.dps=40
HERE=pathlib.Path(__file__).resolve().parent

def local(coeff,case,X):
    eps,v,g,L=constants(case)
    x0,te=entry(X,mp.mpf(0),g)
    x,px,ps,elapsed=evaluate(coeff,x0)
    d=mp.matrix([mp.diff(lambda xx:evaluate(coeff,xx)[j],x0) for j in range(4)])
    rad=3+X;root=3+x0;k=g*v/3;a=mp.mpf('.3')
    dx0=rad/root
    tX=g*a/(k*rad*root)+d[3]*dx0
    tZ=-1/(k*rad)
    V=mp.matrix([px/g,-ps/g])
    A=mp.matrix([[d[0]*dx0-V[0]*tX,-V[0]*tZ],[-V[1]*tX,-V[1]*tZ]])
    B=mp.matrix([[d[1]*dx0/g,0],[-d[2]*dx0/g,0]])
    # Rest-frame simultaneity stretches longitudinal lab separations by gamma.
    G=mp.eye(2)+(g*g*eps/(g+1))*(V*V.T)
    A=G*A;B=g*G*B
    C=mp.fsum(A[1,j]*B[0,j]-A[0,j]*B[1,j] for j in range(2))
    D0=mp.fsum(a*a for a in A);D1=2*mp.fsum(A[i,j]*B[i,j] for i in range(2) for j in range(2));D2=mp.fsum(b*b for b in B)
    gradient=B*A**-1
    return dict(x=str(X),omega_exit=str(C/D0),C=str(C),D0=str(D0),D1=str(D1),D2=str(D2),half_vorticity_y=str((gradient[0,1]-gradient[1,0])/2),A=[[str(A[i,j]) for j in range(2)] for i in range(2)],B=[[str(B[i,j]) for j in range(2)] for i in range(2)])

def main():
    out={};fig,axs=plt.subplots(2,1,figsize=(9,7),layout='constrained',sharex=True)
    labels={'relativistic_center':'Relativistic: c = 1 m/s','si_center':'SI: c = 299792458 m/s'}
    for ax,case in zip(axs,labels):
        coeff=[[mp.mpf(x) for x in row] for row in json.loads((HERE/case/'transfer_coefficients.json').read_text())['coefficients']]
        xs=[mp.mpf('.44')*(2*mp.mpf(i)/400-1) for i in range(401)]
        rows=[local(coeff,case,x) for x in xs]
        table=[local(coeff,case,mp.mpf(x)) for x in ['-.44','-.33','-.22','-.11','0','.11','.22','.33','.44']]
        roots=[]
        for a,b in zip(rows[:-1],rows[1:]):
            if mp.mpf(a['omega_exit'])*mp.mpf(b['omega_exit'])<0:
                root=mp.findroot(lambda x:mp.mpf(local(coeff,case,x)['C']),(mp.mpf(a['x']),mp.mpf(b['x'])))
                roots.append(str(root))
        out[case]=dict(curve=rows,table=table,zeros=roots,max_abs_half_vorticity=str(max(abs(mp.mpf(r['half_vorticity_y'])) for r in rows)))
        x=np.array([float(r['x']) for r in rows]);omega=np.array([float(r['omega_exit']) for r in rows])
        ax.plot(x,omega,color='#187aa8',lw=2,label='At center exit (proper time 0)')
        ax.axhline(0,color='gray',lw=.8);ax.axvline(0,color='gray',ls=':',lw=.8)
        ax.set_title(labels[case]);ax.set_ylabel('Fitted angular velocity about Y (rad/s)');ax.grid(alpha=.25)
        ax.ticklabel_format(axis='y',style='sci',scilimits=(0,0));ax.legend(fontsize=8)
        print(case, 'zero positions',roots,'max half curl',out[case]['max_abs_half_vorticity'])
        print([(r['x'],r['omega_exit']) for r in table])
    axs[-1].set_xlabel('Initial radial offset x (m); positive = farther from flip axis')
    fig.suptitle('Infinitesimal material cube: outgoing rigid-fit angular velocity')
    fig.savefig(HERE/'local-angular-velocity.png',dpi=170);plt.close(fig)
    out['metadata']=dict(definition='Least-squares rotation of the infinitesimal initial isotropic material cube, in its outgoing center-particle rest frame. This is not half the velocity-field curl.',time='Proper time delta measured from center-particle exit event. Outgoing inertial extensions define the limiting simultaneity slice.',formula='omega_y(x,delta)=C(x)/(D0(x)+D1(x)*delta+D2(x)*delta^2)',axes='A and B rows are outgoing world X,Z; columns are initial material X,Z; material Y is unchanged.',units='x in m, delta in s, omega in rad/s',geometry='R=2,a=.3,h=.12,axis distance=3,center speed=.4; original cube halfwidth=.44',size='limit of initial cube side length tending to zero; no arbitrary finite cube side assigned')
    (HERE/'local-angular-velocity.json').write_text(json.dumps(out,indent=2))

if __name__=='__main__':main()
