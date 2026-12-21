import numpy as np,json,gzip,base64
from realize import STEPS,HERE
def encode(p):
    return base64.b64encode(gzip.compress(p.astype('<f4').tobytes(),compresslevel=2,mtime=0)).decode()
def build():
    records=[]
    for n in STEPS:
        s=np.load(HERE/f'strips_{n}.npz')
        f=np.load(HERE/f'meridian_{n}.npz')
        info=json.loads(str(s['summary']))
        # Only the visualization copy uses FP32. Preserve the FP64 positions on disk.
        records.append(dict(**info,x=f['x'].tolist(),dist=f['ds'].tolist(),
            data=encode(np.concatenate([f['P'].ravel(),s['Q'].ravel(),f['color'].ravel()]))))
    out=HERE.parent/'单门_赤道带孔嵌入.html'
    template=(HERE/'cut.html.in').read_text(encoding='utf-8')
    out.write_text(template.replace('/*DATA*/',json.dumps(records,allow_nan=False,separators=(',',':'))),encoding='utf-8')
    print(out,out.stat().st_size)
if __name__=='__main__':build()
