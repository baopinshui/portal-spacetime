from pathlib import Path
import json
from build import w,start,end,bg,overlay
src=(w.parent/'chapter-six-matched-flip/install.jsx').read_text('utf8')
src=src.replace('start=97354,split=98492,end=99299',f'start={start},end={end}').replace('chapter-six-matched-flip','chapter-seven-dust-speed')
src=src[:src.index(' var table=')]+' var table='+json.dumps([[0,start,end,bg],[1,start,end,overlay]],ensure_ascii=False)+';\n'+src[src.index(' function save'):]
src=src.replace('at(0,96985)','at(0,108927)').replace('第六节_沿法向远离并回望B门.mp4','第七节_蓝色质点阵逐级加密为尘埃方块.mp4').replace("+split+' '","")
(w/'install.jsx').write_text(src,'utf8')
sample=[start-1,start,start+90,start+220,start+320,start+420,start+545,start+790,start+1100,end-1]
sample=sorted(set(x for x in sample if start-1<=x<end))
src=(w.parent/'chapter-seven-dust-lattice/proof.jsx').read_text('utf8').replace('chapter-seven-dust-lattice','chapter-seven-dust-speed')
lo=src.index('var frames=');hi=src.index(';for(var i=',lo);src=src[:lo]+'var frames='+json.dumps(sample)+src[hi:]
(w/'proof.jsx').write_text(src,'utf8')
