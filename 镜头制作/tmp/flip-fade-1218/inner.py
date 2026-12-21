from render import *
import re
from PIL import Image
import numpy as np
def modify(m):
 s=m.group()
 if 'q=Z.yzw;rayTime=Z.x;' not in s or 'bool traceStopped' not in s or 'void pgMotionTransit(' not in s:return s
 s=s.replace('void pgMotionTransit(int pair,','void pgMotionTransit(float outerScale,int pair,').replace('pgMotionTransit(rayPair,','pgMotionTransit(rayScale,rayPair,')
 s=s.replace('if(boundary||segmentOnly)break;','if(boundary||segmentOnly||(F.x<0. && stopTrace(-F.x*outerScale)))break;')
 s=s.replace('q=Z.yzw;rayTime=Z.x;', 'float beforeFreq=-rayDT*rayScale;q=Z.yzw;rayTime=Z.x;')
 s=s.replace('iter+=pgStepCount-1;totalSteps=iter+1;', '''iter+=pgStepCount-1;totalSteps=iter+1;
      float nowFreq=-rayDT*rayScale;
      if(nowFreq>0.&&stopTrace(nowFreq)&&(uCamChart==0||(nowFreq-beforeFreq)*(nowFreq*exp2(energyExponent)-1.)>=0.)){
        sourceEnergy=nowFreq;nearestRow=-1;done=true;traceStopped=true;break;
      }''')
 print(s[:42],s.count('pgMotionTransit(rayScale,'),s.count('float nowFreq'),flush=True)
 return s

for n,h,c,k,t in reversed(shots):
 d=w/('new-'+n)
 src=(d/'trace.html').read_text('utf8')
 src=re.sub(r'<script id="[^"]+" [^>]+>.*?</script>',modify,src,flags=re.S)
 (d/'interior.html').write_text(src,'utf8')
 ctrl=(d/'multi.cjs').read_text('utf8').replace("'trace.html'","'interior.html'")
 jobs=[[768,q,debug] for q in (64,256,4096) for debug in (5,0)]
 ctrl=re.sub(r'for \(const entry of .*?\)\{','for (const entry of '+json.dumps(jobs)+'){',ctrl)
 (d/'interior.cjs').write_text(ctrl,'utf8')
 sp.run(['node','interior.cjs','interior','--frames='+str(k)],cwd=d,timeout=150,check=True)
 for bud,trace,debug in jobs:
    if debug:
        a=np.array(Image.open(d/'interior'/f'{bud}-{trace}-{debug}.png'))[:,:,0]
        print(n,bud,trace,'debug',np.bincount(a.ravel())[:10],np.sum(a>4),flush=True)
