from check import *
def getlines():
 sys.path.insert(0,str(here.parent/'chapter-six-intuition'))
 os.chdir(here.parents[1])
 try:
  from captions import captions
  lines=[(a-first,b-first,t) for a,b,t in captions('剪辑/传送门.prproj') if first<=a<first+seq.N]
 finally:os.chdir(here)
 print(lines,flush=True)
 assert [(a,b) for a,b,t in lines]==[(0,278),(278,580),(580,762),(762,1079),(1079,1409)]
 return lines

def continuity():
 traj=json.loads(Path('take.json').read_text('utf8'))
 assert len(traj)==seq.N
 p=np.array([f['camera']['state']['q'] for f in traj])
 fwd=np.array([f['camera']['forward'] for f in traj])
 rad=np.linalg.norm((p-seq.O)[:,[0,2]],axis=1)
 ang=np.unwrap(np.arctan2(p[:,0]-seq.O[0],p[:,2]-seq.O[2]))
 speed=60*np.linalg.norm(np.diff(p,axis=0),axis=1)
 yaw=np.unwrap(np.arctan2(-fwd[:,0],-fwd[:,2]))
 times=np.array([f['camera']['coordinateTime']/seq.C for f in traj])
 assert np.allclose(times,30.3+np.arange(seq.N)/60,rtol=0,atol=1e-10)
 assert abs(ang[579]-ang[0]-2*np.pi)<1e-9 and np.allclose(rad[:580],seq.r0)
 assert min(speed[469:])>0 and np.max(abs(np.diff(speed[469:])))<.20
 assert max(abs(np.diff(yaw[469:])))<.014
 assert np.min(np.linalg.norm((p[469:]-seq.A)[:,1:],axis=1))>1.2
 assert p[-1,0]>seq.A[0]+.09 and fwd[-1,0]<-.99
 assert abs((times[580]*2-(74+32/60))-5.4)<1e-9
 assert abs(times[904]-times[580]-5.4)<1e-9
 print('speeds',speed[578:581],speed[760:763],speed[1077:1080],speed[-1],flush=True)
 print('min FOV',min(f['fov'] for f in traj),'last pos',p[-1],'head',fwd[-1],flush=True)
 assert cv.absdiff(cv.imread('frames/test/0468.png'),cv.imread(str(pic(468)))).mean()<.10
def checkpiece(i):
 a,b=cuts[i:i+2]
 for k in sorted(set([a,b-1,(a+b)//2]+[j for j in (467,468,469,542,578,581,614,682,760,763,901,944,1078,1080,1220,1407) if a<=j<b])):
  tag=still(staged(i,True),k-a,True)
  assert tag[:600,:384].tobytes()==upper(k) and not tag[:,384:,3].any() and not tag[600:,:,3].any(),('label',k)
  raw=np.asarray(Image.open(pic(k)))[:,:,:3]
  new=still(staged(i),k-a)
  d=cv.absdiff(raw,new).mean()
  assert d<4,(k,d)
  if k in [a,b-1]: print('encoded',k,'difference',round(d,3),flush=True)
def preview(lines,part=4):
 offset=412
 n=cuts[part]-offset
 args=ffargs()+['-filter_complex_threads','4']
 for u in [False,True]:
  f=scratch/('caption.ffconcat' if u else 'base.ffconcat')
  f.write_text('ffconcat version 1.0\n'+''.join("file '%s'\nduration %.10f\n"%(safe(staged(i,u)),(cuts[i+1]-cuts[i])/60) for i in range(part)),'utf8')
  args+=['-threads','3','-f','concat','-safe','0','-i',f]
 filters=['[0:v]trim=start_frame=%d,setpts=N/(60*TB)[sc];[1:v]trim=start_frame=%d,setpts=N/(60*TB)[fg];[sc][fg]overlay=format=yuv420:shortest=1'%(offset,offset)]
 for a,b,t in lines:
  if b<=offset or a>=cuts[part]:continue
  filters.append("drawtext=fontfile='C\\:/Windows/Fonts/msyhbd.ttc':text='%s':fontsize=41:fontcolor=white:x=(w-tw)/2:y=1008-th/2:borderw=3:bordercolor=black@0.95:enable='between(n,%d,%d)'"%(t,max(0,a-offset),b-1-offset))
 filters.append('scale=1280:720:flags=lanczos,setsar=1,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709')
 result=scratch/('preview.mp4' if part==4 else 'preview%d.mp4'%part)
 sp.run(args+['-filter_complex',','.join(filters),'-frames:v',str(n),'-an','-c:v','libx264','-crf','15','-threads','6','-preset','veryfast','-g','60','-movflags','+faststart',result],check=True)
 cap=cv.VideoCapture(str(result))
 assert cap.isOpened() and abs(cap.get(cv.CAP_PROP_FPS)-60)<.001
 diffs=[];last=None;views=[]
 keys=[468,525,560,579,580,603,630,652,685,743,761,762,830,904,940,983,1023,1078,1079,1145,1190,1252,1350,1408]
 for k in range(offset,cuts[part]):
  ok,img=cap.read()
  assert ok and img.shape==(720,1280,3),(k,cuts[part])
  thumb=cv.resize(img,(320,180),interpolation=cv.INTER_AREA)
  if last is not None:diffs.append(cv.absdiff(thumb,last).mean())
  last=thumb
  if k in keys:views.append(cv.resize(img,(368,207),interpolation=cv.INTER_AREA))
  if k in [630,761,762,904,1079,1350]:cv.imwrite('still-%04d.png'%k,img)
 assert not cap.read()[0];cap.release()
 while len(views)%4:views.append(np.zeros_like(views[0]))
 print('frames',n,'peak',max(diffs),'at',offset+np.argmax(diffs)+1,'cut delta',[(k,round(diffs[k-offset-1],2)) for k in [469,580,762,1079] if k<cuts[part]],flush=True)
 cv.imwrite('proof%d.jpg'%part,np.vstack([np.hstack(views[j:j+4]) for j in range(0,len(views),4)]),[cv.IMWRITE_JPEG_QUALITY,95])

def publish():
 export=here.parents[1]/'视频输出/第八节_从B穿出的小门与A内黑区_带前镜预览.mp4'
 for src,dst in [(scratch/'preview.mp4',export)]+[(staged(i,u),target(i,u)) for i in range(4) for u in [False,True] if not (i==0 and u)]:
  if not dst.exists():shutil.copy2(src,dst)
  assert hashlib.sha256(src.read_bytes()).digest()==hashlib.sha256(dst.read_bytes()).digest()
  print(dst)
 s=json.dumps(plan(),ensure_ascii=False)
 Path('plan.json').write_text(s,'utf8')
 tmpl=Path('install.tmpl').read_text('utf8')
 assert tmpl.count('INSERT_MEDIA')==tmpl.count('OLD_MEDIA')==1
 Path('install.jsx').write_text(tmpl.replace('INSERT_MEDIA',s).replace('OLD_MEDIA',json.dumps(prev,ensure_ascii=False)),'utf8')

if __name__=='__main__':
 if 'publish' in sys.argv:publish()
 else:
  lines=getlines()
  continuity()
  part=int(sys.argv[1]) if len(sys.argv)>1 else 4
  for i in range(part):
   for j in range(1200):
    if staged(i).exists():break
    if 'master error' in Path('render.log').read_text('utf8'):raise RuntimeError('renderer')
    time.sleep(.4)
   checkpiece(i)
  preview(lines,part)
