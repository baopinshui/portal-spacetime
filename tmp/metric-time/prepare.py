from pathlib import Path
import io,json,base64,numpy as np
from PIL import Image
from matplotlib import rcParams
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
d=Path('tmp/metric-time');old=Path('tmp/induced-metric')
labels=json.loads((old/'labels.json').read_text());rcParams['mathtext.fontset']='stix'
for k,expr,col in [('newcyl',r'\mathrm{d}s^2=-c^2\,\mathrm{d}t^2+\mathrm{d}x^2+h^2\,\mathrm{d}\theta^2','#f5f8ee'),('newcap',r'\mathrm{d}s^2=-c^2\,\mathrm{d}t^2+h^2\,\mathrm{d}\theta^2','#fff5f1')]:
 fig=Figure(figsize=(12,1.8),dpi=110,facecolor='none');FigureCanvasAgg(fig);fig.text(.02,.36,'$'+expr+'$',size=34,color=col);fig.canvas.draw();im=Image.frombytes('RGBA',fig.canvas.get_width_height(),fig.canvas.buffer_rgba().tobytes());im=im.crop(im.getbbox());buf=io.BytesIO();im.save(buf,format='PNG');labels[k]='data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()
for k in ('cyl','cap1','newcyl','newcap'):
 im=Image.open(io.BytesIO(base64.b64decode(labels[k].split(',')[1])));a=np.array(im)[:,:,3];ink=(a.max(axis=0)>0);print(k,im.size,[(i,j) for i,j in zip(np.where(np.diff(np.r_[0,ink,0].astype(int))==1)[0],np.where(np.diff(np.r_[0,ink,0].astype(int))==-1)[0])])
(d/'labels.json').write_text(json.dumps(labels))
s=(old/'scene.js').read_text(encoding='utf-8-sig').replace('const im=labels[name];ctx.save();',"if(['cyl','cap1','cap2'].includes(name))return;const im=labels[name];ctx.save();")
(d/'base.js').write_text(s,encoding='utf8')
