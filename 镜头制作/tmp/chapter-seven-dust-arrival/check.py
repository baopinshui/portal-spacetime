from pathlib import Path
import re,sys
p=Path(__file__).resolve().parent
s=(p/'shot.html').read_text('utf8')
def tag(m):
 shader=m[0]
 if 'int events=0' not in shader or 'outColor' not in shader:return shader
 shader=shader.replace('int events=0','int firstGate=-1;int events=0').replace('q+=v*tp;lengthRay+=tp;rayTime+=rayDT*tp;externalToThroat4','if(firstGate==1 && hitMouth==1){outColor=vec4(1.,0.,.6549,1.);return;}if(firstGate<0)firstGate=hitMouth;q+=v*tp;lengthRay+=tp;rayTime+=rayDT*tp;externalToThroat4')
 return shader
s=re.sub(r'<script id="[^"]+" type="x-shader/x-fragment">.*?</script>',tag,s,flags=re.S)
(p/'raycheck.html').write_text(s,'utf8')
(p/'check.cjs').write_text((p/'render.cjs').read_text().replace('/shot.html','/raycheck.html'),'utf8')
