from render import *
from PIL import Image
import numpy as np
jobs=[(768,0,5),(4096,4096,5),(4096,4096,0),(4096,64,5),(4096,64,0),(4096,256,5),(4096,256,0)]
for name,h,c,k,t in shots:
 d=w/('new-'+name)
 ctrl=(d/'proof.cjs').read_text('utf8')
 html=(d/(h+'.html')).read_text('utf8')
 html=html.replace('window.compoundFrame=k=>{','window.compoundFrame=(k,bud,trace,debug)=>{settings.budget=bud;settings.shiftTraceEnabled=trace>0;settings.shiftTraceLimit=trace||4096;settings.debug=debug;')
 (d/'trace.html').write_text(html,'utf8')
 ctrl=ctrl.replace("'"+h+".html'","'trace.html'")
 ctrl=ctrl[:ctrl.index('for(const i of frames)')]+"""
for (const entry of """+json.dumps(jobs)+"""){
 const f=path.join(out,entry.join('-')+'.png');
 fs.writeFileSync(f,Buffer.from(await ev('compoundFrame('+[frames[0],...entry].join(',')+')'),'base64'));
}
"""+ctrl[ctrl.index("fs.writeFileSync(path.join(out,'info.json')"):]
 (d/'multi.cjs').write_text(ctrl,'utf8')
 sp.run(['node','multi.cjs','trace','--frames='+str(k)],cwd=d,timeout=130,check=True)
 for bud,trace,debug in jobs:
    if debug:
        a=np.array(Image.open(d/'trace'/f'{bud}-{trace}-{debug}.png'))[:,:,0]
        print(name,bud,trace,'debug',np.bincount(a.ravel())[:10],np.sum(a>4),flush=True)
