from read_caps import *
from fractions import Fraction as F
dur=lambda t:F(int(width(t)*2)*150,23)+30
for start in [97,132,135]:
 base=int(a[start][0])//4233600000;s=F(0);opts=[F(i,46) for i in range(-23,23)]
 for j in range(start,len(caps)):
  s+=dur(caps[j]);obs=int(a[j][1])//4233600000
  good=[v for v in opts if base+int(v+s+F(1,2))==obs]
  if not good:
   print('drift',start,j,obs,base+int(s+F(1,2)),opts);break
  opts=good
 else: print('phases',start,opts)
for j in range(125,138):print(j,caps[j],(int(a[j][1])-int(a[j][0]))//4233600000,float(dur(caps[j])))
