from build import *
os.chdir(d)
dst=d/'MC缩放门_PR预览.mp4'
# The two PR composite samples supply the still plate and the exact caption raster.
args=[ff,'-v','error','-nostdin','-y','-i',media/name]
for n in (123756,124059):
 args.extend(['-framerate','60','-i',d/f'pr-{n}.png'])
graph="""[0:v]format=rgb24,crop=1666:872:127:87,lut1d=file=pr.cube[pip];
[1:v]format=rgb24,tpad=stop_mode=clone:stop=302[a];
[2:v]format=rgb24,tpad=stop_mode=clone:stop=212[b];
[a][b]concat=n=2:v=1:a=0,settb=1/60,setpts=N[pr];
[pr][pip]overlay=format=rgb:x=127:y=87:shortest=1,scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p[out]"""
sp.run([*args,'-filter_complex_threads','6','-filter_complex',graph,'-map','[out]','-an','-frames:v','516','-r','60','-threads','10','-c:v','libx264','-preset','veryfast','-crf','15','-g','60','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',dst],check=True)
st,=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-loglevel','error','-show_streams','-of','json',dst]))['streams']
print(dst,dst.stat().st_size,st['nb_frames'],st['duration'],st['r_frame_rate'])
assert st['nb_frames']=='516' and st['r_frame_rate']=='60/1'
import numpy as np
from PIL import Image
for i in (0,302,303,515):
 raw=sp.check_output([ff,'-v','error','-ss',str(i/60),'-i',dst,'-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-'])
 frame=np.frombuffer(raw,'u1').reshape(1080,1920,3)
 prframe=np.asarray(Image.open(d/f'pr-{123756+i}.png').convert('RGB'))
 delta=np.abs(prframe.astype('i2')-frame)
 print('mean absolute error',i,delta.mean(),delta[975:].mean())
 assert delta.mean()<4 and delta[975:].mean()<3