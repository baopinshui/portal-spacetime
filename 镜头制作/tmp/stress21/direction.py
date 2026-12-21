from pathlib import Path
import re,base64
p=Path('tmp/stress21')
# On the bar, larger absolute magnitude is at the top; the tick labels give signed energy.
source=(p/'jet.py').read_text(encoding='utf-8-sig')
part=source[:source.index('html=(root/')]+source[source.index('fig=plt.figure'):source.index('js=(root/')].replace('Normalize(-1,0),ticks=[-1,-.5,0]','Normalize(0,1),ticks=[0,.5,1]').replace("['−1','−0.5','0']","['0','−0.5','−1']")
ns={};exec(part,ns)
s=(p/'scene.js').read_text(encoding='utf-8')
s=re.sub(r'data:image/png;base64,[A-Za-z0-9+/=]+',lambda m:'data:image/png;base64,'+ns['b64'],s,count=1)
(p/'scene.js').write_text(s,encoding='utf-8')
s=(p/'desk.html').read_text(encoding='utf-8').replace('floor((1.-minusKrel)*255.+.5)','floor(minusKrel*255.+.5)')
(p/'desk.html').write_text(s,encoding='utf-8')
