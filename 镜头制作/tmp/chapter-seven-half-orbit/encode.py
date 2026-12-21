from pathlib import Path
import json,cv2,subprocess,imageio_ffmpeg,sys
import numpy as np
from PIL import Image
w=Path(__file__).resolve().parent
files=sorted((w/'native').glob('f*.png'));assert len(files)==356
states=json.loads((w/'states.json').read_text('utf8'));target=json.loads((w.parents[1]/'视频输出/新度规高精度/09_dust_rel_flip_overview.scene.json').read_text('utf8'))
from half import cube,A1 as endA,B1 as endB,basis,aYaw1,endEye,original
endBasis=basis(aYaw1);base=original[0]
first,last=states[0],states[-1]
assert np.allclose(first['eye'],base['eye']) and np.allclose(first['forward'],base['forward'])
for k in ('eye','forward'):
 assert np.linalg.norm(np.asarray(last[k])-states[-2][k])<.0002
assert np.allclose(last['eye'],endEye) and np.linalg.norm(np.array(endEye)-cube)<4
assert np.allclose(last['mouths'][1]['center'],endA) and np.allclose(last['mouths'][1]['basis'],endBasis)
assert np.allclose(last['mouths'][0]['center'],endB) and np.allclose(last['mouths'][0]['basis'],np.eye(3))
assert all('motion' not in m and np.linalg.norm(m['velocity'])==0 for s in states for m in s['mouths'])
assert last['objects']==target['objects'] and last['settings']['lightSpeed']==target['settings']['lightSpeed'] and all(np.isclose(v,target['params'][k]) for k,v in last['params'].items())
old=np.asarray(Image.open(w.parent/'chapter-seven-pyramid-debris/native/f1151.png').convert('RGB'),dtype=float);first=np.asarray(Image.open(files[0]).convert('RGB'),dtype=float);print('first frame mean error against pre-transition',np.abs(old-first).mean())
name='第七节_承接回撤并半圈环绕A门.mp4';output=w.parents[1]/'剪辑/视频'/name
assert not output.exists()
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-framerate','60','-start_number','0','-i',str(w/'native/f%04d.png'),'-frames:v','356','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1','-an','-c:v','libx264','-threads','8','-preset','fast','-crf','15','-g','120','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(w/name)],check=True)
cap=cv2.VideoCapture(str(w/name));assert [cap.get(n) for n in (3,4,5,7)]==[1920,1080,60,356];cap.release();(w/name).rename(output);print(name)
