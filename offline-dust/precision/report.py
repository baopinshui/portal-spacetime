import json
import numpy as np
import mpmath as mp
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from compute import HERE,coefficients,angular
mp.mp.dps=40
fig,axes=plt.subplots(2,2,figsize=(12,7),layout='constrained')
rows=[]
for i,case in enumerate(['relativistic_center','si_center']):
    s=json.loads((HERE/case/'summary.json').read_text());q=json.loads((HERE/case/'quality.json').read_text())
    nodes=[[mp.mpf(v) for v in json.loads((HERE/case/f'node_{j:02d}.json').read_text())['final']] for j in range(0,33,2)]
    half=angular(coefficients(nodes),case,24,True)
    interpolation=abs(mp.mpf(half['L_com_per_rest_mass'])-mp.mpf(s['gauss24']['L_com_per_rest_mass']))
    row=dict(case=case,fixed_original_grid=s['original_grid'],continuous_uniform_cube=s['gauss24'],
             degree16_vs32_angular_difference=mp.nstr(interpolation,20),
             old_fixed_grid_L_lab_bias=q['old_minus_reference_L_lab'],
             integration40_vs50_state_max=max(float(r['max_state_error_40_vs50']) for r in q['precision_refinement']),
             interpolation_vs_independent_state_max=float(q['max_32degree_template_vs_independent_50digit_error']),
             old_position_error=q['old_saved_9particle_max_position_error'],old_momentum_error=q['old_saved_9particle_max_momentum_error'],
             main_max_energy_error=float(s['max_template_energy_error']),check50_max_energy_error=float(q['max_50digit_energy_drift']))
    rows.append(row)
    for r in q['old_trajectory_error_profiles']:
        t=[a['tau'] for a in r['errors']]
        axes[i,0].semilogy(t,[max(a['position_error'],1e-18) for a in r['errors']],lw=.8)
    axes[i,0].set(title=case+' | original RK4 position error',xlabel='mouth proper time',ylabel='max coordinate error')
    for k,color in enumerate(['#d49418','#3186bd','#31a577']):
        for j,r in enumerate(q['double_interior_checks']):
            axes[i,1].semilogy([p['z'] for p in r['profile']],[max(max(p['double_component_errors'][k]),1e-18) for p in r['profile']],color=color,lw=.8,label=('DOP853 tol='+str(q['double_tol_cases'][k])) if j==0 else None)
    r=q['precision_refinement'][0]
    axes[i,1].semilogy(np.linspace(0,1,21),[max(float(a),1e-45) for a in r['by_progress']],label='40 vs 50 decimal digits',color='#9b57bc',lw=1.5)
    axes[i,1].set(title=case+' | smooth seam-to-seam integration',xlabel='throat progress',ylabel='max state component difference')
    for ax in axes[i]:ax.grid(alpha=.25)
    axes[i,1].legend(fontsize=8)
fig.savefig(HERE/'integration-errors.png',dpi=160)
(HERE/'final-report.json').write_text(json.dumps(rows,indent=2))
print(json.dumps(rows,indent=2))
