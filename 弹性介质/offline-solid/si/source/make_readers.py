"""Derive SI-aware recovery and exterior continuation from the existing readers."""
import pathlib
HERE=pathlib.Path(__file__).resolve().parent
s=(HERE.parent/'reader.py').read_text()
s=s.replace('from solid import Solid,settime,ELL','ELL=np.pi*.12/2').replace("def restore(path,checkpoint='final',threads=8,gpu=False):", "def restore(path,checkpoint='final',threads=8,gpu=False):\n    from solid import Solid,settime")
s=s.replace("law=cfg.get('law','lognh'))", "law=cfg.get('law','causal'),c=cfg.get('solver_c',cfg['c_m_s']))")
s=s.replace('spin=.2):','spin=.2,c=299792458.):')
s=s.replace('1/np.sqrt(1-speed**2)', '1/np.sqrt(1-(speed/c)**2) if c else 1')
s=s.replace('1/np.sqrt(1-(speed/c)**2) if c else 1 if radius else 1','1/np.sqrt(1-(speed/c)**2) if radius and c else 1')
s=s.replace('(speed*z if radius else 0)', '(speed*z/c**2 if radius and c else 0)')
(HERE/'reader.py').write_text(s)
s=(HERE.parent/'coast.py').read_text()
s=s.replace('v2=V@V;gamma=1/np.sqrt(1-v2);boost=(gamma-1)/v2 if v2>1e-20 else .5',"eps=parameters.get('inverse_c_squared',1/299792458.**2);v2=V@V;gamma=1/np.sqrt(1-eps*v2);boost=eps*gamma*gamma/(gamma+1)")
s=s.replace('sigma+r@V','sigma+eps*(r@V)').replace('1+u@V','1+eps*(u@V)')
s=s.replace('gamma=1/np.sqrt(1-V@V);boost=(gamma-1)/(V@V) if V@V>1e-20 else .5',"c=cfg.get('solver_c',cfg['c_m_s']);eps=1/c**2 if c else 0.;gamma=1/np.sqrt(1-eps*(V@V));boost=eps*gamma*gamma/(gamma+1)")
s=s.replace('rest_time=-gamma*(r@V)','rest_time=-gamma*eps*(r@V)')
s=s.replace('pars=dict(tau0=', 'pars=dict(inverse_c_squared=eps,c_m_s=cfg[\'c_m_s\'],tau0=')
s=s.replace("checks['max_rotational_speed_rest']<1", "eps*checks['max_rotational_speed_rest']**2<1")
(HERE/'coast.py').write_text(s)
