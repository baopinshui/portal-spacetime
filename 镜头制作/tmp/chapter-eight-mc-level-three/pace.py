from record import d,ff,sp
import numpy as np
import itertools as it
raw=sp.check_output([ff,'-v','error','-i',d/'level3.mp4','-vf','crop=1200:676:20:98,scale=120:68:flags=area,format=gray','-f','rawvideo','-'])
a=np.frombuffer(raw,'u1').reshape(-1,68,120)
b=np.abs(np.diff(a.astype('i2'),axis=0)).mean((1,2))
for i in range(360,1200,60):
 m=b[i:i+60];print(i,round(i/60,2),len(m[m>.35]),max([len(list(g)) if k else 0 for k,g in it.groupby(m<.35)]),round(m.max(),2),round(m.mean(),2))
for i in range(410,1160,10):
 if b[i:i+10].max()<0.5:print('freeze',i)
sp.run([ff,'-v','error','-y','-i',d/'level3.mp4','-vf',r"select=between(n\,480\,1110)*not(mod(n\,30)),crop=1200:676:20:98,scale=340:192,tile=4x6:padding=2",'-frames:v','1','-update','1',d/'choose.jpg'],check=True)