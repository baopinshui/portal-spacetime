from pathlib import Path
import numpy as np,json,sys
from copy import deepcopy
w=Path(__file__).resolve().parent;prev=w.parent/'chapter-seven-dust-lattice'
start=109404;end=110695
bg='第七节_尘埃共速推导绕方块.mp4'
overlay='第七节_尘埃出射速度推导_纯公式.mov'
if __name__=='__main__':
 s=json.loads((prev/'states.json').read_text('utf8'))[-1];C=np.array([3.,0,0]);v=np.array(s['eye'])-C;r=np.hypot(v[0],v[2]);a0=np.arctan2(v[2],v[0]);aim=C+[0.,-.008,0.];frames=[]
 for i in range(end-start):
  # Match the settled end of the previous take, then keep a slow constant orbit.
  t=i/60;w0=.85
  u=min(t/w0,1.);elapsed=w0*(u**3-.5*u**4)+max(0.,t-w0)
  a=a0+np.deg2rad(2.35)*elapsed
  eye=C+[r*np.cos(a),v[1],r*np.sin(a)]
  f=deepcopy(s);f['eye']=eye.tolist();f['forward']=((aim-eye)/np.linalg.norm(aim-eye)).tolist()
  frames.append(f)
 (w/'states.json').write_text(json.dumps(frames,ensure_ascii=False,separators=(',',':')),'utf8')
 template=(prev/'shot.html').read_text('utf8').replace('const spread=Math.min(1,k/40);','const spread=1;').replace('const offsets=k===0?[[0,0]]:','const offsets=')
 # Bind the unchanged simulation scene once; subsequent frames solely move the camera.
 template=template.replace('studioTransition=true;try{setScene(p);}finally{studioTransition=false;}','if(!window.dustSceneLoaded){studioTransition=true;try{setScene(p);}finally{studioTransition=false;}window.dustSceneLoaded=true;}')
 (w/'shot.html').write_text(template,'utf8')
 (w/'render.cjs').write_text((prev/'render.cjs').read_text().replace('18730','18731').replace('range(0,477)',f'range(0,{end-start})'),'utf8')
