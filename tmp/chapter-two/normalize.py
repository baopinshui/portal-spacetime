from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess as sp,imageio_ffmpeg as iff
r=Path('tmp/chapter-two');out=Path('剪辑/视频');ff=iff.get_ffmpeg_exe()
def render(group):
 start,end,title=group;name=title+'_60p.mp4'
 p=r/name
 color=['-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709']
 d=sp.Popen([ff,'-loglevel','error','-i',str(r/'master.mp4'),'-vf',f'trim=start_frame={start}:end_frame={end}','-fps_mode','passthrough',*color,'-pix_fmt','yuv420p','-f','rawvideo','pipe:1'],stdout=sp.PIPE)
 sp.run([ff,'-loglevel','error','-y','-f','rawvideo','-pix_fmt','yuv420p','-s','1920x1080','-r','60',*color,'-i','pipe:0','-an','-c:v','libx264','-threads','5','-preset','fast','-crf','15',*color,'-movflags','+faststart',str(p)],stdin=d.stdout,check=True);d.stdout.close();assert d.wait()==0
 assert not (out/name).exists();p.rename(out/name)
with ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(render,[(343,640,'第二节_从二维到三维_章节标题'),(640,1029,'第二节_回到桌面曲面')]))
