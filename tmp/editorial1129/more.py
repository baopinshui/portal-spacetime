from read_caps import *
from fractions import Fraction
dt=lambda s:Fraction(int(width(s)*2)*150,23)+30
T=4233600000
for i in range(91,111):print(i,(int(a[i][0])//T,int(a[i][1])//T),float(dt(caps[i])),caps[i])
for i in (8,9,10,11,16,17,18): print(i,d_full.paragraphs[i].text if i>=10 else (d_full.paragraphs[i].text[-150:],d_full.paragraphs[i].text[:130]))
print('full asides',re.findall(r'（[^（）]*）|\([^()]*\)',''.join(p.text for p in d_full.paragraphs)))
