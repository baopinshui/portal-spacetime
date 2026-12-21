from pathlib import Path
from PIL import Image
import numpy as np,json
w=Path(__file__).resolve().parent
m=np.array(Image.open(w/'depth/f0540.png').convert('RGB'))
x=1+m[:,:,0]/255*1.25
ink=np.array(Image.open(w/'ink.png'))>220
for txt,l,t,s in json.loads((w/'layout.json').read_text('utf8')):
 out=[]
 for i,ch in enumerate(txt):
    j=l+i*s;mask=ink[t:t+s,j:j+s];h=x[t:t+s,j:j+s][mask]
    out.append((ch,*[round(float(np.mean(h<v)),2) for v in [1.63,1.72,1.82,1.9]]))
 print(out)
