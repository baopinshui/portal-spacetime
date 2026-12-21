from pathlib import Path
import json,numpy as np
w=Path(__file__).resolve().parent; s=(w/'shot.html').read_text('utf8')
m=json.loads((w/'manifest.json').read_text('utf8'))['physics']['mouths'][1]
def vec(v):return 'vec3('+','.join(f'{i:.9f}' for i in v)+')'
x='dot(point.xyz-'+vec(m['center'])+','+vec(-np.array(m['basis'][0]))+')'
s=s.replace('solidColor=esPalette(stress,uSolidRange.x);',f'solidColor=vec3(clamp(({x}-1.)/1.25,0.,1.));')
s=s.replace('uniform int uRimEnabled,uRimNodes','#define SECTION_DEPTH_DEBUG\nuniform int uRimEnabled,uRimNodes')
s=s.replace('if(uDebug==1&&!singular','\n#ifdef SECTION_DEPTH_DEBUG\nif(done&&solidNearest&&uRimEnabled!=0){outColor=vec4(solidColor,1.);return;}\n#endif\nif(uDebug==1&&!singular')
(w/'depth.html').write_text(s,'utf8');(w/'depth.cjs').write_text((w/'render.cjs').read_text('utf8').replace('/shot.html','/depth.html'),'utf8')
