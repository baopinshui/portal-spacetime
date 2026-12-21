from pathlib import Path
import shutil

w=Path(__file__).resolve().parent
prev=w.parent/'chapter-seven-dust-roll'
script=(prev/'roll.js').read_text('utf8')
script=script.replace('for(let k=0;k<163;k++){','''const sourceAt=k=>k*162/445;
  const ticks=[0];
  for(let j=0;j<163;j++)ticks.push(ticks[j]+.024+.013*Math.max(0,Math.min(1,(j-95)/45)));
  const tau=x=>{const i=Math.floor(x);return ticks[i]+(x-i)*(ticks[i+1]-ticks[i]);};
  for(let k=0;k<446;k++){''')
script=script.replace('const dt=.024+.013*Math.max(0,Math.min(1,(k-95)/45));','if(k===445)break;\n    const dt=tau(sourceAt(k+1))-tau(sourceAt(k));')
script=script.replace('if(k>96){','const sourceFrame=sourceAt(k);\n    if(sourceFrame>96){').replace('(k-96)/58','(sourceFrame-96)/58')
script=script.replace('i===162','i===445')
page=(prev/'roll.html').read_text('utf8')
a=page.index('window.beginCompound=');b=page.index('syncParameters();syncCameraUI();initialize();',a)
(w/'roll.html').write_text(page[:a]+script+page[b:],'utf8')
shutil.copyfile(prev/'roll.json',w/'roll.json')
(w/'render.cjs').write_text((prev/'render.cjs').read_text('utf8').replace('/tmp/chapter-seven-dust-roll/', '/tmp/chapter-seven-dust-even/'),'utf8')
