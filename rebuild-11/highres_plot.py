from pathlib import Path
import json,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
O=Path(__file__).resolve().parent;H=O/'highres'
names=['rel_center','soft_center','rel_roll','si_soft_roll','rel_flip_edge_far'];conv=json.loads((H/'fem-convergence.json').read_text())
fig,axs=plt.subplots(2,2,figsize=(12,8),constrained_layout=True)
for name in names:
 d=json.loads((H/'production'/name/'diagnostics.json').read_text());t=np.array([r['t'] for r in d]);stretch=[max(abs(r['max_stretch']-1),abs(r['min_stretch']-1)) for r in d];energy=np.maximum([abs(r['energy_relative_error']) for r in d],1e-16)
 axs[0,0].plot(t,stretch,label=name,lw=1.3);axs[0,1].semilogy(t,energy,label=name,lw=1.3)
 for ax,key in [(axs[1,0],'spatial_n24_vs_n48'),(axs[1,1],'temporal_dt300_vs600_n24')]:
  rows=conv[name][key]['rows'];ax.semilogy([r['t'] for r in rows],np.maximum([r['position_rms'] for r in rows],1e-16),label=name,lw=1.3)
for ax,title,ylabel in zip(axs.flat,['Maximum principal stretch deviation','Relative conserved-energy drift','Spatial refinement: 24 to 48 elements per edge','Time refinement: dt 1/300 to 1/600 at n=24'],['max |stretch - 1|','|E / E0 - 1|','Position RMS difference [m]','Position RMS difference [m]']):
 ax.set(title=title,xlabel='Common portal time [s]',ylabel=ylabel);ax.grid(alpha=.25);ax.legend(fontsize=7)
fig.suptitle('New common-motion-flat metric: numerical validation',fontsize=15)
fig.savefig(H/'validation.png',dpi=180);plt.close(fig)
