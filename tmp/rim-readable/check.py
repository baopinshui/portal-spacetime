from pathlib import Path
import av
import numpy as np

def read(path,k):
    with av.open(str(path)) as c:
        s=c.streams.video[0]
        tick=int(k/s.average_rate/s.time_base)
        c.seek(tick,stream=s)
        return next(f for f in c.decode(s) if f.pts>=tick).to_ndarray(format='rgba')

base=Path('剪辑/视频')
thin=base/'第三节_总静能薄门极限_公式衬底.mov'
si=base/'第三节_薄门静能代入数值_连续底.mov'
alphas=[int(read(thin,k)[30,650,3]) for k in (235,236,242,248,254,260,300,542)]
print('Backing opacity progression:',alphas)
assert alphas[0]==0 and alphas[1]==0
assert 0<alphas[2]<alphas[3]<alphas[4]<alphas[5]
assert alphas[5]==alphas[6]==alphas[7]==212
assert read(thin,260)[180,1150,3]==212
a,b=read(thin,542),read(si,0)
print('Overlay join mean difference:',np.abs(a.astype(float)-b).mean())
assert np.abs(a.astype(float)-b).mean()<.05
assert np.array_equal(b[400:,1200:,3],np.zeros_like(b[400:,1200:,3]))
