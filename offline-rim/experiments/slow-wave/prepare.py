"""Prepare a slower material without modifying the checkpointed solver sources."""
import json,sys,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;SOLVER=HERE.parents[1]
sys.path.insert(0,str(SOLVER))
from run_three import scenario_configs
from model import validate,plan

def main():
    c=scenario_configs()[0][2];p=c['materials']['gel'];target=.75
    old2=(p['bulk']+4*(p['mu']+p['muv'])/3)/p['rho'];factor=target**2/old2
    for key in ['mu','bulk','muv','Gf']:p[key]*=factor
    p['label']='Slow-wave gel-like surrogate: cL=0.75 m/s, uniformly scaled stiffness and fracture energy'
    c['experiment']=dict(label='慢波速 · 门外径向入射',target_longitudinal_speed_m_s=target,
        material_scale_factor=factor,scaled_fields=['mu','bulk','muv','Gf'],
        preserved=['density','Poisson ratio','damage onset strain','relaxation time','mesh','geometry','initial velocity'],
        origin='User requested slower waves after checkpointing the 3-direction gel experiment')
    validate(c)
    (HERE/'config.json').write_text(json.dumps(c,ensure_ascii=False,indent=2),encoding='utf8')
    (HERE/'plan.json').write_text(json.dumps(plan(c,'gel'),ensure_ascii=False,indent=2),encoding='utf8')
    readiness=json.loads((SOLVER/'verification.json').read_text(encoding='utf8'))
    assert readiness['status']=='passed'
    print(json.dumps(dict(config=str(HERE/'config.json'),scale=factor,material=p,plan=plan(c,'gel')),ensure_ascii=False,indent=2))

if __name__=='__main__':main()
