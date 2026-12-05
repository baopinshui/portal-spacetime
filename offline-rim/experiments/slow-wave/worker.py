import argparse,json,os,subprocess,sys,time
from pathlib import Path

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--html',type=Path,required=True);args=ap.parse_args()
    here=Path(__file__).resolve().parent;solver=here.parents[1];sys.path.insert(0,str(solver))
    from run import write_json
    started=time.time();folder=args.output
    def status(phase,**extra):write_json(folder/'job.json',dict(status=phase,pid=os.getpid(),started_unix=started,**extra))
    try:
        status('running')
        subprocess.run([sys.executable,'-u',str(solver/'run.py'),'--run','--config',str(here/'config.json'),
            '--material','gel','--output',str(folder)],cwd=solver,check=True)
        summary=json.loads((folder/'gel'/'summary.json').read_text(encoding='utf8'));status('exporting',summary=summary)
        from export_preview import export
        preview=export(folder/'gel'/'simulation.h5',args.html)
        status('finished',summary=summary,preview=preview,finished_unix=time.time())
        print(json.dumps(preview,ensure_ascii=False),flush=True)
    except BaseException as exc:
        status('failed',error=str(exc),finished_unix=time.time());raise

if __name__=='__main__':main()
