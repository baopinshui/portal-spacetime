from read_caps import *
from fractions import Fraction
T=4233600000
dn=lambda s:Fraction(int(width(s)*2)*150,23)+30
valid=[i for i in range(46) if all(int((f:=sum(map(dn,caps[401:j])))+Fraction(i,46)+Fraction(1,2)) == (int(a[j][0])-int(a[401][0]))//T for j in range(401,len(a)))]
print('valid phase',valid)
for i in (401,402,403,404):
 raw=base64.b64decode(a[i][2]);print(i,len(raw),struct.unpack_from('<I',raw)[0],len(raw)-(raw.index(caps[i].encode())+len(caps[i].encode())))
