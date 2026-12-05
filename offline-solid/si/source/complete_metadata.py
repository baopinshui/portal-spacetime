import pathlib,json,hashlib
import h5py
HERE=pathlib.Path(__file__).resolve().parent
for label,offset in [('near',-1),('center',0),('far',1)]:
 root=HERE/'results'/f'hard_{label}_p16_dt240'
 config=dict(schema='portal-solid-si-linear-modal-1',units=dict(length='m',time='s',density='kg/m3',specific_energy='J/kg'),c_m_s=299792458.,solver_c='analytic Newtonian limit',geometry=dict(R=2,a=.3,h=.12,axis_distance=3,center_speed=.4,lab_omega=.4/3,cube_radial_offset=offset,gluing='preserve',twist=0),cube_half=.44,density_kg_m3=1000.,material=dict(mu_Pa=4.5e9,muv_Pa=2.5e9,lambda_Pa=0,relax_seconds=.4),start=-6,end=48,polynomial_order=16,elastic_modes=575,forcing_dt=1/240,approximation='Leading small-strain modal response with first-order feedback on the bulk motion. Remaining rotation/field/nonlinear-material terms are not all included; residual magnitude recorded in summary.',source_sha256={name:hashlib.sha256((HERE/name).read_bytes()).hexdigest() for name in ['hard_rigid.py','hard_elastic.py','audit_hard.py']})
 (root/'config.json').write_text(json.dumps(config,indent=2))
 with h5py.File(root/'simulation.h5','r+') as f:f.attrs['config_json']=json.dumps(config)
print('Hard-model parameters and source hashes recorded.')
