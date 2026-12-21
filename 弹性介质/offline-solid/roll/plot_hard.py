import pathlib,json
import h5py,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
HERE=pathlib.Path(__file__).resolve().parent
s=json.loads((HERE/'results/hard_p16_dt480/summary.json').read_text());a=json.loads((HERE/'hard_audit.json').read_text());rows=a['field_samples']
with h5py.File(HERE/'results/hard_p16_dt480/simulation.h5') as f:
    t=f['t'][:];y=f['rigid_state'][:];heat=f['modal_heat'][:].sum(1);corr=f['rigid_first_order_correction'][:]
fig,axs=plt.subplots(2,2,figsize=(10,7),layout='constrained')
tr=[r['t'] for r in rows];axs[0,0].plot(tr,[r['max_principal_stress_Pa'] for r in rows]);axs[0,0].set_ylabel('Sampled max |principal stress| (Pa)')
axs[0,1].plot(tr,[r['max_displacement_m']*1e9 for r in rows]);axs[0,1].set_ylabel('Sampled max elastic displacement (nm)')
axs[1,0].plot(t,(-y[:,1]-.5)*1e3);axs[1,0].set_ylabel('Leading bulk speed change (mm/s)')
axs[1,1].plot(t,heat*1e11,label='Dissipated specific energy');axs[1,1].set_ylabel('Dissipated specific energy (10^-11 J/kg)')
for ax in axs.flat:ax.set_xlim(-2,5);ax.set_xlabel('Time (s)');ax.grid(alpha=.25)
fig.suptitle('SI stiff cube through an axially rolling portal — 3-D, 7359 modes')
fig.savefig(HERE/'hard-fields.png',dpi=170)
