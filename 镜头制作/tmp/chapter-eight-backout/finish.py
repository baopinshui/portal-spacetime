from check import *
def check():
 frames=json.loads(Path('take.json').read_text('utf8'))['frames']
 c0,c1=frames[0],frames[-1]
 last=seq.last
 for f in ['state','E','forward','up']:
  assert np.allclose(c0['camera'][f],last['camera'][f]) if f!='state' else c0['camera'][f]==last['camera'][f]
 assert c0['fov']==last['fov'] and c0['fade']==1 and c1['fade']==0
 assert all(np.isclose(v['camera']['properTime']-u['camera']['properTime'],seq.pre.C/60,atol=.0001) for u,v in zip(frames,frames[1:]))
 assert all(f['fade']==0 or f['mouths']==seq.source['mouths'] for f in frames)
 assert [k for k,f in enumerate(frames) if f['camera']['state']['chart']]==[35,36]
 assert all(x['scale']<=y['scale'] and x['fade']>=y['fade'] for x,y in zip(frames,frames[1:]))
 A,B=c1['mouths'];delta=np.array(B['center'])-np.array(A['center'])
 assert np.allclose(A['basis'][2],delta/np.linalg.norm(delta)) and np.allclose(B['basis'][2],-delta/np.linalg.norm(delta))
 assert [g['weylScale'] for g in (A,B)]==[1,.5]
 assert all(f['mouths']==c1['mouths'] and f['camera']['state']==c1['camera']['state'] and f['camera']['E']==c1['camera']['E'] for f in frames[186:])
 print('aligned',delta,'hold',len(frames[186:]),'alpha zero',min(f['k'] for f in frames if f['fade']==0))
 prev=json.loads(Path('../chapter-eight-clock-edges/plan.json').read_text('utf8'))[-1]
 assert np.array_equal(still(Path(prev[3]),276,True),still(staged(0,True),0,True))
 for k in [0,35,36,63,91,136,184,199]:
  tag=still(staged(0,True),k,True)
  assert tag[:640,:384].tobytes()==upper(k) and not tag[:,384:,3].any() and not tag[640:,:,3].any()
  raw=np.asarray(Image.open(source/('%04d.png'%k)))[:,:,:3]
  new=still(staged(0),k)
  d=cv.absdiff(raw,new).mean()
  print(k,'mean abs.',round(d,2))
  assert d<4
 assert cv.absdiff(still(Path(prev[2]),276),still(staged(0),0)).mean()<2
def publish():
 for u in (False,True):
  src,dst=staged(0,u),target(0,u)
  if not dst.exists():shutil.copy2(src,dst)
  assert hashlib.sha256(src.read_bytes()).digest()==hashlib.sha256(dst.read_bytes()).digest()
 s=json.dumps(plan(),ensure_ascii=False)
 Path('plan.json').write_text(s,'utf8')
 Path('install.jsx').write_text(Path('install.tmpl').read_text('utf8').replace('INSERT_MEDIA',s),'utf8')
if __name__=='__main__':check();publish()
