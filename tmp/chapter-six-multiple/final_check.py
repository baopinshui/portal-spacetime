from pathlib import Path
import json,re,sys,subprocess
import numpy as np
from PIL import Image
w=Path(__file__).resolve().parent
s=(w/'setup_mask.py').read_text('utf8');ns={}
exec(s[s.index('def instrument('):s.index('src=(w.parent')],ns)
src=(w/'scene.html').read_text('utf8')
src=re.sub(r'<script[^>]*type="x-shader/[^"]+"[^>]*>[\s\S]*?</script>',ns['instrument'],src)
src=src.replace('const p=frames[k];','const which=k;k=450;const p=frames[k];')
src=src.replace("draw(view,true);ctx.drawImage(canvas,0,0);return film.toDataURL('image/jpeg',.977)","if(params.a!==0||params.h!==0)throw Error('Expected exact thin gate');settings.debug=60;if(which===0)settings.fov=110;draw(view,true);ctx.drawImage(canvas,0,0);return film.toDataURL('image/png')")
(w/'check.html').write_text(src,'utf8')
s=(w/'render.cjs').read_text('utf8').replace("'probe.html':'scene.html'","'probe.html':'check.html'").replace("mode==='probe'?'.png':'.jpg'","'.png'")
(w/'check-render.cjs').write_text(s,'utf8')
subprocess.run(['node',w/'check-render.cjs','check','--frames=0,1'],check=True)
rays=json.loads((w/'rays.json').read_text())['rays']
for j,fov in enumerate((110,80)):
    a=np.array(Image.open(w/'cache/check'/f'f{j:04d}.png'))
    for n,r in enumerate(rays,1):
        x,y=np.rint((np.array(r['pixel'])+.5-[480,540])*np.tan(np.deg2rad(55))/np.tan(np.deg2rad(fov/2))+[480,540]-.5).astype(int)
        assert 0<=x<960 and 0<=y<1080 and tuple(a[y,x,:3])==(n,8,0),(n,x,y,a[y,x])
    print(fov, 'all six orders verified on GPU',np.count_nonzero((a[:,:,0]==6)&(a[:,:,2]==0)),'pixels with six same-mouth reflections')
