from base import *
os.chdir(old)
dst=d/'MC小窗首尾过渡.mp4'
args=[ff,'-v','error','-nostdin','-y','-i',media/b]
for n in (123858,124059):
 args.extend(['-framerate','60','-i',d/f'out-{n}.png'])
for n,src in [(123690,'pr-'),(124206,'out-')]:
 args+=['-threads','4','-framerate','60','-start_number',str(n),'-i',d/(src+'%06d.png')]
graph="""[0:v]trim=start_frame=102:end_frame=450,setpts=PTS-STARTPTS,format=rgb24,crop=1666:872:127:87,lut1d=file=pr.cube[pip];
[1:v]format=rgb24,tpad=stop_mode=clone:stop=200[a];
[2:v]format=rgb24,tpad=stop_mode=clone:stop=146[b];
[a][b]concat=n=2:v=1:a=0,settb=1/60,setpts=N[pr];
[pr][pip]overlay=format=rgb:x=127:y=87:shortest=1,format=rgb24[mid];
[3:v]trim=end_frame=168,setpts=PTS-STARTPTS,format=rgb24[head];
[4:v]trim=end_frame=168,setpts=PTS-STARTPTS,format=rgb24[tail];
[head][mid][tail]concat=n=3:v=1:a=0,settb=1/60,setpts=N,scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p[out]"""
sp.run([*args,'-filter_complex_threads','6','-filter_complex',graph,'-map','[out]','-an','-frames:v','684','-r','60','-threads','10','-c:v','libx264','-preset','veryfast','-crf','14','-g','60','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',dst],check=True)
st,=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-loglevel','error','-show_streams','-of','json',dst]))['streams']
print(dst,dst.stat().st_size,st['nb_frames'],st['duration'],st['r_frame_rate'])
assert st['nb_frames']=='684' and st['r_frame_rate']=='60/1'
import numpy as np
from PIL import Image
for k in (123738,123756,123778,123857,123858,124058,124059,124205,124206,124255,124272,124294,124373):
 raw=sp.check_output([ff,'-v','error','-ss',str((k-123690)/60),'-i',dst,'-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-'])
 frame=np.frombuffer(raw,'u1').reshape(1080,1920,3)
 prframe=np.asarray(Image.open(d/(('pr-' if k<123858 else 'out-')+str(k)+'.png')).convert('RGB'))
 delta=np.abs(prframe.astype('i2')-frame)
 print(k,round(delta.mean(),2),round(delta[975:].mean(),2))
 assert delta.mean()<4 and delta[975:].mean()<3