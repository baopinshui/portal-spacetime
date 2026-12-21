from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import sys,os,subprocess as sp,json
w=Path(__file__).resolve().parent;root=w.parents[1];media=root/'剪辑/视频'
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/bin/ffmpeg.exe'))
probe=ff.with_name('ffprobe.exe')
os.chdir(root)
sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
from captions import captions
c=captions(w/'before.prproj')
assert [(a,b) for a,b,t in c[433:444]]==[(122452,122743),(122743,122930),(122930,123201),(123201,123531),(123531,123756),(123756,124059),(124059,124272),(124272,124615),(124615,124906),(124906,125171),(125171,125410)]
x=c[434][0]; y=c[435][0];z=c[438][0];a=c[440][0];b=c[441][0];cross=(a+b+1)//2
v1='第七节_答案_桌面虚焦.mp4';v2='第七节_答案_optozorax原片_白框.mov';v3='第七节_答案_四分之一处落印.mov'
source='第八节_口袋维度引片淡出.mov'
mark='第八节_口袋维度红叉淡出.mov'
n1='第八节_口袋维度_延续答案桌面.mp4'
n2='第八节_止步于此_原片退场.mov'
n3='第八节_止步于此_印章退场.mov'
n4='第八节_不可能的_延续答案桌面.mp4'
# video track, sequence in/out (exclusive), file, original media in/out, total
rows=[[0,x,z,n1,0,z-x,z-x],[1,x,y,n2,0,y-x,y-x],[2,x,y,n3,0,y-x,y-x],[1,y,z,source,0,z-y,1169],
      [0,a,b,n4,0,b-a,b-a],[1,a,b,source,z-y,1169,1169],[2,cross,b,mark,0,b-cross,b-cross]]
assert z-y==826 and b-a==343 and cross==124444
def run(cmd):
 sp.run([ff,'-loglevel','error','-nostdin','-y',*cmd],check=True)
def check(p,n,alpha):
 info,=json.loads(sp.check_output([probe,'-v','error','-show_streams','-of','json',p]))['streams']
 assert (int(info['nb_frames']),info['r_frame_rate'],info['width'],info['height'],info['pix_fmt'])==(n,'60/1',1920,1080,'argb' if alpha else 'yuv420p'),(p,info)
def make(job):
 file,old,oldframes,n,alpha=job
 out=w/file
 if not out.exists():
  tmp=w/('partial-'+file)
  vf=f'trim=start_frame={oldframes-1},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop={n-1},setsar=1'
  if alpha:
   # Both layers are held at the same exact last source frame. A brief opacity tail hands back to the original plate.
   vf+=f',format=argb,fade=t=out:start_frame={n-35}:nb_frames=34:alpha=1'
   codec=['-c:v','qtrle','-g','120','-pix_fmt','argb']
  else:
   codec=['-c:v','libx264','-preset','veryfast','-tune','stillimage','-qp','7','-g','120','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709']
  run(['-threads','3','-i',media/old,'-filter_threads','2','-an','-vf',vf,'-frames:v',str(n),*codec,'-threads','4','-movflags','+faststart',tmp])
  check(tmp,n,alpha);tmp.rename(out)
 check(out,n,alpha)
 dest=media/file
 if not dest.exists():os.link(out,dest)
 assert os.path.samefile(out,dest)
 print('ready',file,n,flush=True)
def main():
 jobs=[(n1,v1,291,z-x,0),(n4,v1,291,b-a,0),(n2,v2,291,y-x,1),(n3,v3,218,y-x,1)]
 with ThreadPoolExecutor(max_workers=3) as ex:list(ex.map(make,jobs))
 check(media/source,1169,1);check(media/mark,171,1)
 (w/'rows.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
 print(rows)
if __name__=='__main__':main()