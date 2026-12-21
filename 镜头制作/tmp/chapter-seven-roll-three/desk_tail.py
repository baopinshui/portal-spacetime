from pathlib import Path
import json,os,subprocess as sp
w=Path(__file__).resolve().parent
old=w.parent/'chapter-seven-rigid-desk'
if not (w/'desk.html').exists():os.link(old/'desk.html',w/'desk.html')
s=(old/'shot.js').read_text('utf8')
# The comparison disks keep their previous travel speed while the tabletop is pushed up.
s=s.replace('clamp((k-699)/214)','Math.max(0,(k-699)/214)')
(w/'shot.js').write_text(s,'utf8')
r=(old/'render.cjs').read_text('utf8')
a=r.index('const scout=');b=r.index('console.log(await ev',a)
r=r[:a]+"""const out=path.join(dir,'desk-tail');fs.mkdirSync(out,{recursive:true});
const count=JSON.parse(fs.readFileSync(path.join(dir,'timing.json'),'utf8')).push;
for(let k=0;k<count;k++){
 const bytes=await ev('renderLesson('+(915+k)+',1920)');
 fs.writeFileSync(path.join(out,String(k).padStart(4,'0')+'.jpg'),Buffer.from(bytes,'base64'));
}
"""+r[b:]
(w/'desk-tail.cjs').write_text(r,'utf8')
sp.run(['node',w/'desk-tail.cjs'],check=True)
