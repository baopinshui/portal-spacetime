"""Let the ongoing evolution preflight each new grid without competing with the film."""
from pathlib import Path
import os,time,sys,re,subprocess
root=Path(__file__).resolve().parent
log=root/'logs/full_15/film'
name=sys.argv[1]
os.environ['NUMBA_NUM_THREADS']='4'
with (log/(name+'.log')).open('a',encoding='utf8',buffering=1) as fout:
    while True:
        p=root/'logs/full_16/run.log'
        if p.exists() and time.time()-p.stat().st_mtime<420:
            s=p.read_bytes()[-12000:].decode('utf-8','ignore')
            v=re.findall(r'accepted (\d+) ',s)
            if v and (int(v[-1])%128>=(93 if name=='render72_light' else 122) or int(v[-1])%128==0) and 'reason=' not in s[-300:]:
                time.sleep(5)
                continue
        print('start',time.ctime(),file=fout)
        ret=subprocess.run([sys.executable,'-B','-u',name+'.py',*sys.argv[2:]],stdout=fout,stderr=subprocess.STDOUT).returncode
        print('exit',ret,time.ctime(),file=fout)
        if ret!=42:sys.exit(ret)
        time.sleep(7)

