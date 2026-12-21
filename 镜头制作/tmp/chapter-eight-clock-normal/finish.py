from deliver import *
from shoot import job
def publish():
  original=json.loads((here.parent/'chapter-eight-clock-test/plan.json').read_text('utf8'))
  jobs=[]
  assert shutil.disk_usage(media).free > 40000000+sum(staged(i).stat().st_size for i in range(7))
  for i,(a,b,old,label) in enumerate(original):
   src,dst=staged(i),target(i)
   assert a==first+cuts[i] and b==first+cuts[i+1] and Path(label)==target(i,True)
   assert Path(old).is_file() and Path(label).is_file()
   if not dst.exists():shutil.copy2(src,dst)
   assert hashlib.sha256(src.read_bytes()).digest()==hashlib.sha256(dst.read_bytes()).digest()
   jobs.append([a,b,Path(old).name,dst.name])
  Path('relink.jsx').write_text(Path('relink.tmpl').read_text('utf8').replace('RELINK',json.dumps(jobs,ensure_ascii=False)),'utf8')
  Path('plan.json').write_text(json.dumps(plan(),ensure_ascii=False),'utf8')
  print('7 files checked and ready')
def full():
 source.mkdir(exist_ok=True)
 for k in range(241):
  fn='%04d.png'%k
  if not (source/fn).exists():os.link(scratch/'intro'/fn,source/fn)
 job('master',range(241,2088),1920,2)
if __name__=='__main__':
 for cmd in sys.argv[1:]:
  if cmd=='run':full()
  if cmd=='encode':
   for i in range(7):encode(i,False)
  if cmd=='publish':publish()
