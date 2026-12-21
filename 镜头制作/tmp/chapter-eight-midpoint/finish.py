from check import *

def getlines():
 sys.path.insert(0,str(here.parent/'chapter-six-intuition'))
 os.chdir(here.parents[1])
 try:
  from captions import captions
  lines=[(a-first,b-first,t) for a,b,t in captions('剪辑/传送门.prproj') if first<=a<first+seq.N]
 finally:
  os.chdir(here)
 print(lines,flush=True)
 assert [(a,b) for a,b,t in lines]==[(0,278),(278,580)]
 return lines

def quality():
 with Image.open(source/'0000.png') as im:
  assert im.size==(1920,1080)
 ref=still(prev[2],199)
 d=cv.absdiff(ref,still(staged(0),0)).mean()
 print('cut',d,flush=True)
 assert d<2
 mask=still(prev[3],199,True)
 for k in [0,112,116,134,156,173,197,198,277,278,401,505,579]:
  assert np.array_equal(mask,still(staged(0,True),k,True))
  raw=np.asarray(Image.open(source/('%04d.png'%k)))[:,:,:3]
  d=cv.absdiff(raw,still(staged(0),k)).mean()
  print(k,'raw vs. encoded',d,flush=True)
  assert d<4

def preview(lines):
 filters=['[0:v][1:v]overlay=format=yuv420:shortest=1']
 for a,b,t in lines:
  filters.append("drawtext=fontfile='C\\:/Windows/Fonts/msyhbd.ttc':text='%s':fontsize=41:fontcolor=white:x=(w-tw)/2:y=1008-th/2:borderw=3:bordercolor=black@0.95:enable='between(n,%d,%d)'"%(t,a,b-1))
 filters.append('scale=1280:720:flags=lanczos,setsar=1,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709')
 result=scratch/'preview-black.mp4'
 args=ffargs()+['-filter_complex_threads','3','-threads','3','-i',staged(0),'-threads','1','-i',staged(0,True),'-filter_complex',','.join(filters),'-frames:v',str(seq.N),'-an','-c:v','libx264','-crf','15','-threads','6','-preset','veryfast','-g','60','-movflags','+faststart',result]
 sp.run(args,check=True)
 cap=cv.VideoCapture(str(result))
 assert cap.isOpened() and abs(cap.get(cv.CAP_PROP_FPS)-60)<.001
 diffs=[];before=None;views=[]
 keys=[0,112,116,125,134,146,156,166,173,188,197,198,278,401,505,579]
 for k in range(seq.N):
  ok,img=cap.read()
  assert ok and img.shape==(720,1280,3)
  thumb=cv.resize(img,(320,180),interpolation=cv.INTER_AREA)
  if before is not None:diffs.append(cv.absdiff(thumb,before).mean())
  before=thumb
  if k==134:
   assert np.max(img[334:358,471:518])<8
   cv.imwrite(str(scratch/'black-134.png'),img)
  if k in keys:views.append(cv.resize(img,(432,243),interpolation=cv.INTER_AREA))
 assert not cap.read()[0];cap.release()
 print('frame diff mean peak peakframe',np.mean(diffs),max(diffs),np.argmax(diffs)+1,flush=True)
 cv.imwrite('proof-black.jpg',np.vstack([np.hstack(views[j:j+4]) for j in range(0,len(views),4)]),[cv.IMWRITE_JPEG_QUALITY,95])

def publish():
 export=here.parents[1]/'视频输出/第八节_双门中点逆时针环绕一周_束缚态黑区_预览.mp4'
 for src,dst in [(scratch/'preview-black.mp4',export)]+[(staged(0,u),target(0,u)) for u in (False,True)]:
  if not dst.exists():shutil.copy2(src,dst)
  assert hashlib.sha256(src.read_bytes()).digest()==hashlib.sha256(dst.read_bytes()).digest()
  print(dst)
 old,=json.loads(Path('plan.json').read_text('utf8'))
 new,=plan()
 assert old[:2]==new[:2] and old[3]==new[3] and old[2]!=new[2]
 assert Path(old[2]).name=='第八节_双门中点逆时针环绕一周.mp4'
 Path('plan-black.json').write_text(json.dumps([new],ensure_ascii=False),'utf8')
 jobs=[[first,first+seq.N,Path(old[2]).name,Path(new[2]).name]]
 tmpl=(here.parent/'chapter-eight-clock-edges/relink.tmpl').read_text('utf8')
 test='jobs.length!==3||jobs[0][0]!==135268||jobs[2][1]!==136167'
 assert test in tmpl and tmpl.count('RELINK')==1
 tmpl=tmpl.replace(test,'jobs.length!==1||jobs[0][0]!==137556||jobs[0][1]!==138136')
 tmpl=tmpl.replace('chapter-eight-clock-edges','chapter-eight-midpoint').replace('before-disk.prproj','before-black-disk.prproj').replace('before-live.prproj','before-black-live.prproj')
 Path('relink.jsx').write_text(tmpl.replace('RELINK',json.dumps(jobs,ensure_ascii=False)),'utf8')

if __name__=='__main__':
 if 'publish' in sys.argv:publish()
 else:
  lines=getlines()
  if 'lines' not in sys.argv:
   quality()
   preview(lines)
