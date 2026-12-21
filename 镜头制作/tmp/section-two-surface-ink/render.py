from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess as sp
p=Path(__file__).resolve().parent
names=['neck-light-lap','steady-plane-passage','cone-readability','rim-orbit-sequence','outer-rim-ba','orbit-back-follow','rim-8192']
def run(n):
 with (p/n/'render.log').open('w',encoding='utf8') as f:sp.run(['node',str(p/n/'run.cjs')],stdout=f,stderr=sp.STDOUT,check=True)
 print(n,flush=True)
with ThreadPoolExecutor(max_workers=2) as ex:list(ex.map(run,names))
