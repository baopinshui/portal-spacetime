"""Download selected simulation data from the public GitHub Releases. Python 3.9+."""
from pathlib import Path
from urllib.request import Request,urlopen
import argparse,json,hashlib,shutil
from collections import defaultdict
index=json.loads(Path(__file__).with_name('index.json').read_text('utf8'))
size=index['part']
api='https://api.github.com/repos/baopinshui/portal-spacetime/releases/'
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('prefix',nargs='?',default='',help='Relative file or directory prefix in index.json')
parser.add_argument('--output',type=Path,default=Path('results'))
parser.add_argument('--download',action='store_true',help='Without this flag only list the selection')
args=parser.parse_args()
parts=defaultdict(list);lengths={}
for name,offset,n in index['files']:
 if not name.startswith(args.prefix):continue
 if not args.download:print(name,n)
 dest=(args.output/name).resolve()
 lengths[dest]=n
 if args.output.resolve() not in dest.parents:raise ValueError(name)
 for i in range(offset//size,(offset+n-1)//size+1):
  a=max(offset,i*size)
  parts[i].append((dest,a-i*size,a-offset,min(offset+n,(i+1)*size)-a))
print(len(parts),'parts, at most',len(parts)*size,'download bytes')
if not args.download:raise SystemExit
def get(url):
 with urlopen(Request(url,headers={'User-Agent':'portal-restore'}),timeout=60) as r:return json.load(r)
assets={}
cache=args.output/'.parts'
cache.mkdir(exist_ok=True,parents=True)
for i,segments in sorted(parts.items()):
 k=i//index['per_release']
 tag='data-local' if k==0 else 'data-'+str(k+1)
 if tag not in assets:
  rid=get(api+'tags/'+tag)['id']
  assets[tag]={}
  for page in range(1,11):
   group=get(api+str(rid)+'/assets?per_page=100&page='+str(page))
   assets[tag].update({a['name']:a for a in group})
   if len(group)<100:break
 part='portal-%05d.bin'%i
 item=assets[tag].get(part)
 if not item or item['state']!='uploaded':raise SystemExit(part+' not yet published. Run again later.')
 tmp=cache/part
 digest=item['digest']
 if (cache/(part+'.ok')).exists() and all(p.exists() and p.stat().st_size>=pos+n for p,_,pos,n in segments):
  if (cache/(part+'.ok')).read_text()==digest+args.prefix:continue
 print('Downloading',part,flush=True)
 with urlopen(item['browser_download_url'],timeout=180) as r,tmp.open('wb') as f:shutil.copyfileobj(r,f,1024**2)
 h=hashlib.sha256()
 with tmp.open('rb') as f:
  for block in iter(lambda:f.read(1024**2),b''):h.update(block)
  if 'sha256:'+h.hexdigest()!=digest:raise IOError('SHA-256 mismatch '+part)
  for dest,start,pos,n in segments:
   dest.parent.mkdir(exist_ok=True,parents=True)
   f.seek(start)
   with dest.open('r+b' if dest.exists() else 'wb') as out:
    out.seek(pos)
    while n:
     data=f.read(min(n,1024**2))
     if not data:raise IOError(part)
     out.write(data);n-=len(data)
    if out.tell()==lengths[dest]:out.truncate()
 (cache/(part+'.ok')).write_text(digest+args.prefix)
 tmp.unlink()
