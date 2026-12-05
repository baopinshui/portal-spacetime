"""Independent higher-precision checks and original trajectory error history."""
import json,time,sys
import numpy as np,h5py,mpmath as mp
from compute import HERE,constants,entry,evaluate,angular
from transfer import solve_mp,solve_double,flow,energy
sys.path.insert(0,str(HERE.parent))
from dust import diagnostic,trapezoid_weights

def coeffs(case):
    d=json.loads((HERE/case/'transfer_coefficients.json').read_text())
    return [[mp.mpf(v) for v in row] for row in d['coefficients']]

def reference_at_tau(sol,te,x0,tau,eps,v,g,L,X,Z):
    end=sol(mp.mpf(1));tx=te+end[3]
    if tau<=te:
        theta=g*tau*v/3
        x=mp.cos(theta)*(3+X)-mp.sin(theta)*Z-3
        s=L+(-mp.sin(theta)*(3+X)-mp.cos(theta)*Z)/g-mp.mpf('.3')
        return [x,s,mp.mpf(0),-g*v],None
    if tau>=tx:
        dt=tau-tx
        return [end[0]+end[1]/g*dt,-L+end[2]/g*dt,end[1],end[2]],None
    z=(tau-te)/end[3]
    for _ in range(8):
        y=sol(z);dz=(y[3]+te-tau)/flow(z,y,eps,mp)[3]
        z=min(mp.mpf(1),max(mp.mpf(0),z-dz))
        if abs(dz)<mp.mpf('1e-38'):break
    y=sol(z)
    return [y[0],L*(1-2*z),y[1],y[2]],z

def check(case):
    begin=time.perf_counter();mp.mp.dps=50
    eps,v,g,L=constants(case);coef=coeffs(case);H0=v*v*g*g/(g+1)
    refs=[(X,Z) for Z in [mp.mpf('-.44'),mp.mpf(0),mp.mpf('.44')] for X in [mp.mpf('-.44'),mp.mpf(0),mp.mpf('.44')]]
    ids=np.array([iz*129+ix for iz in [0,64,128] for ix in [0,64,128]])
    with h5py.File(HERE.parent/'results'/case/'simulation.h5') as f:
        ts=f['trajectory/tau'][:];old=f['trajectory/state'][:,ids,:]
        coast=f['coast/state'][:];ct=float(f['coast'].attrs['tau'])
    profiles=[];cache={};maxinter=mp.mpf(0);maxhighH=mp.mpf(0);maxdouble=0.;double_records=[]
    for index,(X,Z) in enumerate(refs):
        x0,te=entry(X,Z,g);key=str(x0)
        if key not in cache:
            sol=solve_mp(x0,eps,'1e-34',26);profile=[]
            doubles=[solve_double(float(x0),float(eps),tol,True) for tol in [1e-9,1e-11,3e-14]]
            for j in range(41):
                z=mp.mpf(j)/40;y=sol(z);he=abs(energy(z,y,eps,mp)-H0);maxhighH=max(maxhighH,he)
                err_double=[]
                for d in doubles:
                    yd=d.sol(float(z));err_double.append([float(abs(mp.mpf(float(yd[k]))-y[k])) for k in range(4)])
                profile.append(dict(z=float(z),high_energy_error=mp.nstr(he,14),double_component_errors=err_double))
            yy=sol(mp.mpf(1));inter=max(abs(a-b) for a,b in zip(yy,evaluate(coef,x0)));maxinter=max(maxinter,inter)
            cache[key]=sol
            double_records.append(dict(entry_x=str(x0),profile=profile,template_vs_50digit_final_error=mp.nstr(inter,20)))
            print(case,'50-digit independent ray',len(cache),'elapsed',round(time.perf_counter()-begin,1),flush=True)
        else:sol=cache[key]
        # Compare directly at each OLD stored time, not an interpolated old trajectory.
        per_ray=[]
        for j,t in enumerate(ts):
            tau=mp.mpf(float(t));ref,z=reference_at_tau(sol,te,x0,tau,eps,v,g,L,X,Z)
            dy=[float(abs(mp.mpf(float(old[j,index,k]))-ref[k])) for k in range(4)]
            per_ray.append(dict(tau=float(t),progress=None if z is None else float(z),position_error=max(dy[:2]),momentum_error=max(dy[2:])))
        profiles.append(dict(reference=[str(X),str(Z)],entry_tau=str(te),exit_tau=str(te+sol(1)[3]),errors=per_ray))
    # Independent interior points not on the spectral node set; compare 40dps
    # Taylor with stricter 50dps Taylor, throughout the entire throat.
    refinement=[]
    for xstr in ['-.371','.073','.389']:
        mp.mp.dps=40;e0,_,_,_=constants(case);low=solve_mp(mp.mpf(xstr),e0,'1e-25',20)
        ys=[[mp.nstr(a,40) for a in low(mp.mpf(j)/20)] for j in range(21)]
        mp.mp.dps=50;eps,v,g,L=constants(case);high=solve_mp(mp.mpf(xstr),eps,'1e-34',26)
        differences=[]
        for j in range(21):
            yy=high(mp.mpf(j)/20);differences.append(max(abs(a-mp.mpf(b)) for a,b in zip(yy,ys[j])))
        refinement.append(dict(entry_x=xstr,max_state_error_40_vs50=mp.nstr(max(differences),20),by_progress=[mp.nstr(e,15) for e in differences]))
    w=trapezoid_weights(128);P=coast[:,2:4];E=np.sqrt(1+float(eps)*np.sum(P*P,axis=1));center=(w*E)@coast[:,:2]/(w@E);r=coast[:,:2]-center
    oldL=float(w@(r[:,0]*P[:,1]-r[:,1]*P[:,0]));new=json.loads((HERE/case/'summary.json').read_text())
    errpos=max(e['position_error'] for p in profiles for e in p['errors']);errmom=max(e['momentum_error'] for p in profiles for e in p['errors'])
    result=dict(case=case,precision_dps=50,tolerance='1e-34',
                max_32degree_template_vs_independent_50digit_error=mp.nstr(maxinter,20),
                max_50digit_energy_drift=mp.nstr(maxhighH,20),precision_refinement=refinement,
                old_original_grid_L_lab=oldL,
                old_minus_reference_L_lab=mp.nstr(mp.mpf(oldL)-mp.mpf(new['original_grid']['L_lab_per_rest_mass']),20),
                old_saved_9particle_max_position_error=errpos,old_saved_9particle_max_momentum_error=errmom,
                double_tol_cases=[1e-9,1e-11,3e-14],double_interior_checks=double_records,
                old_trajectory_error_profiles=profiles,seconds=time.perf_counter()-begin)
    (HERE/case/'quality.json').write_text(json.dumps(result,indent=2));print('QUALITY',case,'old maximum errors',errpos,errmom,'old L bias',result['old_minus_reference_L_lab'],flush=True)
    return result

if __name__=='__main__':
    for case in sys.argv[1:] or ['relativistic_center','si_center']:check(case)
