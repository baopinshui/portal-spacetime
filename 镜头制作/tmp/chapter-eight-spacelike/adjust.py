from pathlib import Path
d=Path(__file__).resolve().parent
s=(d/'scene.py').read_text('utf8')
s=s.replace('import math,json,sys','import math,json\nfrom scipy.optimize import brentq\nfrom functools import lru_cache')
a=s.index('def camera(')
s=s[:a]+'''@lru_cache(None)
def middle_bearing(r):
    # In the horizontal plane, outside the pillar, w=z**(1-iK)/(1-iK)
    # maps a ray to a line. At tangency its impact parameter contains
    # exp(K*theta), so the two silhouettes are slightly asymmetric.
    K=math.log(2)/(2*pi)
    def grazing(sign):
        def residual(alpha):
            theta=sign*pi/2+alpha-K*math.log(r)
            return sin(alpha-atan(K))+sign*math.exp(K*theta)/(r*math.hypot(1,K))
        return brentq(residual,-.3,.5)
    return .5*(grazing(1)+grazing(-1))
''' +s[a:]
s=s[:s.index('    # For horizontal')]+'''    target=a+pi+middle_bearing(math.hypot(*last['eye'][:2]))
''' +s[s.index('    pan='):]
s=s.replace("    if len(sys.argv)>1:last['time']=float(sys.argv[1])\n",'')
(d/'scene.py').write_text(s,'utf8')
s=(d/'finish.py').read_text('utf8').replace("d/'final'/","d/'corrected'/")
(d/'finish.py').write_text(s,'utf8')
p=d/'install.jsx'
s=p.read_text('utf-8-sig').replace(' var tracks='," prev[0]=File(folder+'第八节_左甩椅子与顺时针绕行_频移_走时修正.mp4');\n var tracks=")
p.write_text(s,'utf-8-sig')