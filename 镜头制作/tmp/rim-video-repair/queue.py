import os, subprocess, sys, time
from pathlib import Path
w=Path(__file__).resolve().parent
for line in (w/sys.argv[1]).read_text(encoding='utf-8-sig').splitlines():
 if not line.strip() or line.startswith('#'):continue
 name,frames,switches,*extra=line.split('|'); env=os.environ.copy();env.update(SLOT=sys.argv[2],FRAMES=frames)
 if extra and extra[0]=='generated':env['GENERATE']='1'
 if len(extra)>1:env['SUBSCRIPT']=extra[1]
 slug=name+'-'+(switches+'-'+frames).replace('--','').replace(' ','_')[:65]
 ok=w/(slug+'.done')
 if ok.exists():continue
 with (w/(slug+'.log')).open('w',encoding='utf8') as f:
  rc=subprocess.run(['node',str(w/'render.cjs'),name,*switches.split()],stdout=f,stderr=subprocess.STDOUT,env=env).returncode
 if rc:print('FAILED',slug,flush=True);continue
 ok.write_text('ok');print('READY',slug,flush=True)
 time.sleep(.6)
