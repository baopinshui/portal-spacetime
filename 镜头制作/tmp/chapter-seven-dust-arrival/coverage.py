from pathlib import Path
import sys,cv2,numpy as np
p=Path(__file__).resolve().parent
groups=[]
for f in sorted((p/sys.argv[1]).glob('f*.png')):
 im=cv2.imread(str(f));mask=np.uint8((im==[167,0,255]).all(2));area=int(mask.sum())
 if area:
  k=int(f.stem[1:]);gg=groups[-1] if groups and groups[-1][-1][0]==k-1 else None
  if gg is None:gg=[];groups.append(gg)
  sz=cv2.connectedComponentsWithStats(mask,8)[2][1:];wide=sz[sz[:,4].argmax()].tolist();gg.append((k,area,wide))
print([(g[0][0],g[-1][0],max(g,key=lambda x:x[1])) for g in groups])
