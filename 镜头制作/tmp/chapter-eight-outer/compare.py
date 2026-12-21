import cv2 as cv,numpy as np
from pathlib import Path
def measure(f):
 b,g,r=cv.split(cv.imread(f).astype('int16'))
 area=np.zeros(r.shape,dtype=bool)
 area[300:855,500:1830]=True
 stats=[]
 for mask in [(r>90)&(g<50)&(b<55)&(r-g>65),(g<70)&(r>155)&(b>155)]:
    stat=max(cv.connectedComponentsWithStats((mask&area).astype('uint8'))[2][1:].tolist(), key=lambda x:x[4])
    stats.append(stat[2:4])
 print(f,stats)
 return np.array(stats)
new='final-134437.png' if Path('final-134437.png').exists() else 'sample120.png'
a=measure('before-134437.png')
b=measure(new)
print('diameter ratio',b/a)

