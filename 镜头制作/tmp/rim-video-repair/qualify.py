from pathlib import Path
import sys,json,subprocess
import numpy as np
from PIL import Image
from encode import items,output,originals,ff,w
def decode(f):
 raw=subprocess.check_output([ff,'-v','error','-threads','3','-i',str(f),'-filter_threads','1','-vf','scale=160:90:flags=area','-pix_fmt','rgb24','-f','rawvideo','-threads','1','-'])
 return np.frombuffer(raw,dtype='uint8').reshape((-1,90,160,3))
def inspect(i):
 a=decode(originals/items[i-1]['name']);b=decode(output(i));assert a.shape==b.shape
 means=[];flashes=[];outside=[];sigs=[]
 for j in range(0,len(a),48):
  af=a[j:j+48].astype('int16');bf=b[j:j+48].astype('int16');delta=abs(af-bf)
  means.extend(np.mean(delta,axis=(1,2,3)).tolist());outside.extend(np.mean(delta.max(axis=-1)>17,axis=(1,2)).tolist());sigs.extend(np.mean(bf,axis=(1,2,3)).tolist())
 assert min(sigs)>0 or np.min(a)==0
 result=dict(frames=len(a),median=float(np.median(means)),maximum=max(means),maximumAt=int(np.argmax(means)),pct95=float(np.percentile(means,95)),maxBigDiffFraction=max(outside),darkest=min(sigs),worst=sorted(range(len(a)),key=lambda j:means[j],reverse=True)[:6])
 (w/f'grading-{i}.json').write_text(json.dumps(result))
 print(i,result,flush=True)
if __name__=='__main__':
 for v in sys.argv[1:]:inspect(int(v))
