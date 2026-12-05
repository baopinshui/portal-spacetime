from pathlib import Path
import os,shutil,subprocess,sys,json,hashlib,time,traceback
from fractions import Fraction
from PIL import Image
w=Path(__file__).resolve().parent
root=w.parents[1];tmp=root/'tmp';os.chdir(root)
frames=w/'frames'; originals=root/'剪辑/视频';out=w/'encoded';out.mkdir(exist_ok=True)
items=json.loads((w/'items.json').read_text('utf8'))
spec=json.loads((w/'source-streams.json').read_text('utf8'))
ff=Path('D:/Flowframes/FlowframesData/pkgs/av/ffmpeg.exe');probe=ff.with_name('ffprobe.exe')
def seq(group,k,folder='delivery',ext='jpg'):return frames/group/folder/f'f{k:04}.{ext}'
def batch(i,paths,crf=15):
 target=out/items[i-1]['name']; folder=w/'pack'/str(i);folder.mkdir(parents=True,exist_ok=True)
 for j,src in enumerate(paths):
  if not src.exists():raise FileNotFoundError(src)
  link=folder/f'f{j:04}.jpg'
  if link.exists() and not os.path.samefile(link,src):link.unlink()
  if not link.exists():os.link(src,link)
 subprocess.run([ff,'-v','error','-y','-threads','3','-framerate','60','-i',folder/'f%04d.jpg','-frames:v',str(len(paths)),'-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1','-c:v','libx264','-threads','5','-preset','veryfast','-crf',str(crf),'-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g','120','-movflags','+faststart',target],check=True)
def original(group,script,replacements):
 f=tmp/group/script;s=f.read_text(encoding='utf-8-sig')
 for a,b in replacements:
  if a not in s:raise RuntimeError(('missing recipe anchor',group,a))
  s=s.replace(a,b)
 env={'__file__':str(f),'__name__':'__main__','W':w,'F':frames,'OUT':out,'MEDIA':originals,'ROOT':root}
 exec(compile(s,str(f),'exec'),env)
def output(i):return out/items[i-1]['name']
def generate(i):
 n=int(spec[str(i)][0].get('nb_frames','1'))
 if i==1:
  original('four-clocks-hypotheses','compose.py',[("dst=media/","dst=OUT/"),("p/phase/f'","F/'four-clocks-hypotheses'/phase/f'")])
 elif i in (2,3,11,16,19,20,21,22,23,24,25,26):
  folder,start={2:('ground-clock-paths',0),3:('path-comparison-portrait',0),11:('momentum-comoving-continuous',0),16:('time-machine-reset',0),19:('spacelike-side-095',0),20:('chirality-static-move',0),21:('chirality-continuous-motion',0),22:('chirality-continuous-motion',356),23:('ground-restore-roll',0),24:('ground-restore-roll',200),25:('classic-sweep-pillar',0),26:('classic-sweep-pillar',349)}[i]
  batch(i,[seq(folder,start+j) for j in range(n)])
 elif i==4:
  original('path-comparison-portrait','banana.py',[("video=media/","video=OUT/"),("load('tmp/path-comparison-portrait/delivery/f0650.jpg')","load(str(F/'path-comparison-portrait/delivery/f0650.jpg'))")])
 elif i==5:shutil.copyfile(seq('overhead-b-pass',0,'scout','png'),output(i))
 elif i==6:
  original('desk-solenoid','transition.py',[("shutil.copyfile(d/'desk.png',desk_path)","desk_path=d/'desk.png'"),("Image.open(media/'第四节_B门","Image.open(OUT/'第四节_B门"),("str(media/'第四节_和乐定义","str(OUT/'第四节_和乐定义")])
 elif i==10:
  original('desk-gates-approach','next.py',[('media = Path("剪辑/视频/第四节_重提原题_双门慢镜背景与快退.mp4")','media = OUT/"第四节_重提原题_双门慢镜背景与快退.mp4"'),('source = work.parent /','source = F /'),('work / "background.mp4"','W / "return-composite.mp4"'),('if media.exists():','if False:')])
 elif i in (12,13,14,15):
  start={12:0,13:971,14:1579,15:1982}[i];batch(i,[seq('holonomy-paper-move' if k<121 else 'gate-a-orbit-shift',k) for k in range(start,start+n)])
 elif i in (17,18):
  links=json.loads((w/'time-links.json').read_text());start=0 if i==17 else 2207
  paths=[]
  for k in range(start,start+n):
   if k<1830:group,idx='time-machine-pass',k
   else:group,idx=links[k][0]
   paths.append(seq(group,idx))
  batch(i,paths)
 elif i==27:batch(i,[frames/'chapter-four-question-ease'/'picture'/f'f{min(k,72):03}.jpg' for k in range(n)])
 elif i==28:
  def origin(k):
   if k<135:return seq('chapter-five-switch',k)
   if 228<=k<=271:return seq('chapter-five-orbit',k,'whip')
   if k<367:return seq('chapter-five-markers',k)
   return seq('chapter-five-orbit',k)
  batch(i,[origin(k) for k in range(n)])
 elif i==29:
  original('chapter-five-desk-split','compose.py',[("left = work.parent /","left = F /"),("out = work / 'composite'","out = F / 'chapter-five-desk-split/composite'"),("out.mkdir(exist_ok=True)","out.mkdir(parents=True,exist_ok=True)")])
  batch(i,[seq('chapter-five-desk-split',k,'composite') for k in range(n)])
 else: raise ValueError(i)
 if i==5:
  a=Image.open(output(i)); assert a.size==(1920,1080) and a.mode==Image.open(originals/items[i-1]['name']).mode
 else:
  got=json.loads(subprocess.check_output([probe,'-v','error','-show_packets','-show_streams','-show_entries','stream=width,height,codec_name,nb_frames,r_frame_rate,time_base,pix_fmt,color_space:packet=pts','-of','json',str(output(i))]));stream,=got['streams']
  for key in 'width height codec_name nb_frames r_frame_rate pix_fmt color_space'.split():assert stream[key]==spec[str(i)][0][key],(i,key,stream)
  assert sorted(int(p['pts'])*Fraction(stream['time_base'])*60 for p in got['packets'])==list(range(n)),i
 (w/f'encoded-{i}.ok').write_text(str(output(i).stat().st_size))
 print('ENCODED',i,n,flush=True)
if __name__=='__main__':
 for i in map(int,sys.argv[1:]):
  if (w/f'encoded-{i}.ok').exists():continue
  try:generate(i)
  except Exception:traceback.print_exc()
