from pathlib import Path
import json,cv2,subprocess,imageio_ffmpeg,sys
import numpy as np
from PIL import Image
w=Path(__file__).resolve().parent
files=sorted((w/'native').glob('f*.png'));assert len(files)==356
states=json.loads((w/'states.json').read_text('utf8'));target=json.loads((w.parents[1]/'视频输出/新度规高精度/09_dust_rel_flip_overview.scene.json').read_text('utf8'))
offsets=[];dirs=[]
for s in states:
 a=s['mouths'][1];basis=np.array(a['basis']);offsets.append((np.array(s['eye'])-a['center'])@basis.T);dirs.append(basis@np.array(s['forward']))
 assert all(np.linalg.norm(m['velocity'])==0 and 'motion' not in m for m in s['mouths'])
offsets=np.array(offsets);az=np.unwrap(np.arctan2(offsets[:,2],offsets[:,0]))
assert abs(abs(az[-1]-az[0])-2*np.pi)<1.e-9 and np.max(np.diff(az))<0
assert np.isclose(np.hypot(*offsets[-1,[0,2]]),7.4)
assert np.linalg.norm(np.array(states[0]['eye'])-json.loads((w.parent/'chapter-seven-simple-scene/states.json').read_text('utf8'))[0]['eye'])<1.e-10
last=states[-1]
for m,u in zip(last['mouths'],target['mouths']):
 assert np.allclose(m['center'],u['center']) and np.allclose(m['basis'],u['basis'])
assert last['objects']==target['objects'] and last['settings']['lightSpeed']==target['settings']['lightSpeed'] and all(np.isclose(v,target['params'][k]) for k,v in last['params'].items())
old=np.asarray(Image.open(w.parent/'chapter-seven-pyramid-debris/native/f1151.png').convert('RGB'),dtype=float);first=np.asarray(Image.open(files[0]).convert('RGB'),dtype=float);print('first frame mean error against pre-transition',np.abs(old-first).mean())
name='第七节_环绕A门过渡到尘埃计算场景.mp4';output=w.parents[1]/'剪辑/视频'/name
assert not output.exists()
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-framerate','60','-start_number','0','-i',str(w/'native/f%04d.png'),'-frames:v','356','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1','-an','-c:v','libx264','-threads','8','-preset','fast','-crf','15','-g','120','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(w/name)],check=True)
cap=cv2.VideoCapture(str(w/name));assert [cap.get(n) for n in (3,4,5,7)]==[1920,1080,60,356];cap.release();(w/name).rename(output);print(name)
