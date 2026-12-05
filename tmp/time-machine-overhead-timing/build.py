from pathlib import Path
import json,numpy as np
from scipy.interpolate import CubicSpline,PchipInterpolator
d=Path('tmp/time-machine-overhead-timing');src=Path('tmp/time-machine-polish')
data=[p for p in json.loads((d/'approach.json').read_text()) if 1810<=p['k']<=1959]
xs=np.array([p['k'] for p in data]);ct=np.array([p['ct'] for p in data])
get=CubicSpline(xs,ct);inv=PchipInterpolator(ct,xs)
start,upper,first,arrive,join=1830,1888,1957,2315,2333
transit,hold,orbit=20,117,251
a=get(start,1);h=(first-upper)/hold;b=get(upper,1)*h;end_acc=get(upper,2)*h*h
def E(u):return u**4*(2.5-3*u+u*u)
def during(u):return transit*(a*u+(b-a)*E(u)+end_acc*transit*(u**5/5-u**4/4))
constant=(get(upper)-get(start)-during(1))/a
entry=start+constant;top=entry+transit;turn=top+hold;rest=turn+orbit
slow=(join-arrive)/(join-rest)
up,down=34,30
fast=((arrive-first)-(up*h+down*slow)/2)/(orbit-(up+down)/2)
def arc(t):
 if t<up:return h*t+(fast-h)*up*E(t/up)
 if t<=orbit-down:return fast*t+(h-fast)*up/2
 n=(t-orbit+down)/down
 return fast*t+(h-fast)*up/2+(slow-fast)*down*E(n)
def mapping(t):
 if t<=start:return t
 if t<entry:return float(inv(get(start)+a*(t-start)))
 if t<top:return float(inv(get(start)+a*constant+during((t-entry)/transit)))
 if t<turn:return upper+(t-top)*h
 if t<rest:return first+arc(t-turn)
 if t<join:return arrive+slow*(t-rest)
 return t
assert max(abs(mapping(t)-v) for t,v in [(top,upper),(turn,first),(rest,arrive),(join,join)])<1e-7
values=[mapping(i) for i in range(start,join+1)];assert min(np.diff(values))>0
(d/'timing.json').write_text(json.dumps(values),'utf8')
print('deceleration, overhead, orbit, parked at source-timeline frames',entry,top,turn,rest,'next',join)
s=(src/'shot.js').read_text('utf8')
s=s.replace('   if(k<join)return arc(k);','''   if(k<0){
     const g=k+first,s=animation(times,g),p=follower(g,s),lab=exit+(s-sout)/.6;
     view(p,76+9*ramp(g,1740,1910),0,1920);ctx.drawImage(canvas,0,0);
     panel(g,lab/24,lab*.6/24);return film.toDataURL('image/jpeg',.965).split(',')[1];
   }
   if(k<join)return arc(k);''')
(d/'shot.js').write_text(s,'utf8')
r=(src/'render.cjs').read_text('utf8');i=r.index("if(process.argv.includes('--audit'))");j=r.index('ws.close();',i)
r=r[:i]+'''const grid=JSON.parse(fs.readFileSync(path.join(dir,'timing.json'),'utf8'));
for(let n=0;n<grid.length;n++){
 const i=n+1830,filename=path.join(out,'f'+String(i).padStart(4,'0')+'.jpg');
 fs.writeFileSync(filename,Buffer.from(await ev('returnFrame('+(grid[n]-1957)+')'),'base64'));
 if(n%120===0)console.log(i);
}
'''+r[j:];(d/'render.cjs').write_text(r,'utf8')
names=['第四节_时间机器_升格上方停留','第四节_时间机器_快速归位接续']
p=(src/'pack.py').read_text('utf8').replace("d=Path('tmp/time-machine-polish')","d=Path('tmp/time-machine-overhead-timing')")
i=p.index('old=');j=p.index(' folder=d/',i)
p=p[:i]+'''old=Path('tmp/time-machine-polish')
for k,j,idx in [(1830,0,1830),(2333,1,126)]:
 diff=abs(pixels(old/f'part{j}'/f'f{idx:04}.jpg')-pixels(fix/f'f{k:04}.jpg')).mean();print('edge',k,diff);assert diff<.3
for j,n,title in [(0,2207,'第四节_时间机器_升格上方停留'),(1,438,'第四节_时间机器_快速归位接续')]:
'''+p[j:];i=p.index('  orig=');j=p.index('  dest=',i);p=p[:i]+'''  k=i+2207*j
  orig=fix/f'f{k:04}.jpg' if 1830<=k<=2333 else old/f'part{j}'/f'f{i:04}.jpg'
'''+p[j:];(d/'pack.py').write_text(p,'utf8')
s=(src/'install.jsx').read_text('utf-8-sig').replace("第四节_时间机器_左上归位过顶'",names[0]+"'").replace("第四节_时间机器_再次穿门收镜'",names[1]+"'").replace("第四节_时间机器_平滑过顶绕行'","第四节_时间机器_左上归位过顶'").replace("第四节_时间机器_平滑归位再穿门'","第四节_时间机器_再次穿门收镜'").replace('time-machine-polish/','time-machine-overhead-timing/').replace('55409+[155,395,600,687]','53452+[1874,1939,2110,2255]')
(d/'install.jsx').write_text(s,'utf-8-sig')
