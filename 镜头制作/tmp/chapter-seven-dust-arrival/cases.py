from pathlib import Path
import json
import arrival
from arrival import *
opts=[(140,180,0,105,180,140,180,-1),(54,94,0,7,170,54,94,-1),(75,115,0,85,220,75,115,-1),(54,94,0,85,220,54,94,-1),(145,183,0,85,220,110,155,-1),(165,205,0,85,220,130,170,-1)]
for n,args in enumerate(opts):
 fr=design(*args)
 for head in ([0,-50,50,90] if n in (0,2,3,4) else [0]):
  if head:
   for i,row in enumerate(fr):
    m=row['mouths'][0];turn=np.deg2rad(head)*smooth((i-12)/45)*(1-smooth((i-args[0])/(args[1]-args[0])));m['basis']=basis(yaw(m['basis'])+turn).tolist()
  case=f'c{n}_{head}';(w/(case+'.json')).write_text(json.dumps(fr,separators=(',',':')),'utf8')
  fr=design(*args)
# Use the exact face hit of both gates for the check. Thin coloured strips along the throat edge don't make a recognizable secondary portal.
s=(w/'raycheck.html').read_text('utf8')
s=s.replace("const states=await(await fetch(location.search.includes('old')?'baseline.json':'states.json')).json(),height=", "let states=await(await fetch('states.json')).json();window.swapShot=async name=>{states=await(await fetch(name+'.json')).json()};const height=")
s=s.replace("window.compoundFrame=async k=>{","window.compoundFrame=async (k,audit)=>{").replace("return film.toDataURL('image/png').split(',')[1];","if(audit){const px=ctx.getImageData(0,0,width,height).data;let count=0,chunk=0,max=0;for(let j=0;j<px.length;j+=4){if(px[j]===255&&px[j+1]===0&&px[j+2]===167){count++;chunk++;max=Math.max(max,chunk)}else chunk=0;}return [count,max]}return film.toDataURL('image/png').split(',')[1];")
s=s.replace('if(firstGate==1 && hitMouth==1)', 'if(firstGate==1 && hitMouth==1 && length(mouthLocalEvent(hitMouth,vec4(rayTime+rayDT*tp,q+v*tp)).yz)<uParams.x-.10)')
(w/'batchcheck.html').write_text(s,'utf8')
s=(w/'render.cjs').read_text('utf8').replace('/shot.html','/batchcheck.html')
s=s[:s.index('for(const i of frames)')]+'''for(const name of process.argv.find(x=>x.startsWith('--cases=')).slice(8).split(',')){
 await ev('swapShot('+JSON.stringify(name)+')');let table=[];
 for(const i of frames){table.push([i,...await ev('compoundFrame('+i+',true)')]);}
 fs.writeFileSync(path.join(out,name+'.json'),JSON.stringify(table));const bySize=[...table].sort((a,b)=>b[1]-a[1]);console.log(name,JSON.stringify(bySize.slice(0,3)));
}
'''+s[s.index('ws.close();'):]
(w/'batch.cjs').write_text(s,'utf8')
