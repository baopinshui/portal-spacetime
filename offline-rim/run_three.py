"""The three user-approved gel/rim experiments; an explicit --run is required."""
import argparse,gc,json,os,time
from pathlib import Path
from model import HERE,load_config,validate,fingerprint,plan
from run import run_one,write_json

CASES=[('exterior_radial','上图：门外沿径向向内'),
       ('interior_radial','中图：门喉内沿径向向外'),
       ('normal_face','下图：沿法向对准门沿')]

def scenario_configs():
    result=[]
    for mode,label in CASES:
        c=load_config()
        c['body'].update(initial_mode=mode,side=.88,speed=3.,center_x=2.,center_y=0.,front_clearance=.2)
        c['solver'].update(n=64,fps=60)
        c['settling']=dict(hold_seconds=2.,minimum_seconds=2.,max_log_length_rate_s=.01,
            rms_log_length_rate_s=.001,damage_change=1e-5,energy_change_fraction=1e-4)
        validate(c);result.append((mode,label,c))
    return result

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run',action='store_true');ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--resume-exterior',action='store_true',help='Resume the committed outer radial checkpoint only')
    args=ap.parse_args();configs=scenario_configs();root=args.output
    if not args.run:
        print(json.dumps([dict(mode=m,label=l,plan=plan(c,'gel')) for m,l,c in configs],ensure_ascii=False,indent=2));return
    report=json.loads((HERE/'verification.json').read_text(encoding='utf8'))
    if report.get('status')!='passed':raise RuntimeError('Verification has not passed')
    if report.get('default_config_fingerprint')!=fingerprint(load_config()):raise RuntimeError('Configuration changed since verification')
    root.mkdir(parents=True,exist_ok=True);lock=root/'batch.lock'
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.write(fd,str(os.getpid()).encode());os.close(fd)
    started=time.time();results=[]
    def publish(status,**more):
        write_json(root/'batch-status.json',dict(status=status,pid=os.getpid(),started_unix=started,
            output=str(root),cases=[dict(mode=m,label=l) for m,l,c in configs],results=results,**more))
    try:
        if args.resume_exterior:
            if not (root/'exterior_radial/gel/simulation.h5').is_file():
                raise FileNotFoundError('Missing outer radial checkpoint')
            if any((root/mode/'gel/simulation.h5').exists() for mode,_ in CASES[1:]):
                raise FileExistsError('The two fresh cases already contain results')
        for i,(mode,label,c) in enumerate(configs):
            publish('running',current_case=i,current_mode=mode,label=label)
            result=run_one(c,'gel',root/mode,args.resume_exterior and i==0,gel_mode='fast')
            results.append(dict(mode=mode,label=label,summary=result))
            from backend import cp
            gc.collect();cp.get_default_memory_pool().free_all_blocks()
        publish('exporting')
        from preview_three import export_three
        preview=export_three(root,CASES)
        publish('finished',finished_unix=time.time(),preview=preview)
    except BaseException as exc:
        publish('failed',error=str(exc),finished_unix=time.time());raise
    finally:lock.unlink(missing_ok=True)

if __name__=='__main__':main()
