from pathlib import Path
import json,re
w=Path(__file__).resolve().parent
old=w.parent/'chapter-five-winding-motion'
prev=w.parent/'chapter-five-dirac-belt'
first,full,end=68822,69048,69855
split=full-first
clips=[(first,full,'第五节_狄拉克纽带接入双门分屏'),(full,end,'第五节_双门平视与四圈解缠绕')]
def sub(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
s=(old/'field.html').read_text('utf8')
start=s.index('vec3 anglesAt('); stop=s.index('vec3 blend(',start)
s=s[:start]+'''// Physical time in the metric and in the moving rim uses the same clock.
const float rollDuration=794./60., shoulder=26./60., velocity=8.*PI/(768./60.);
vec3 movement(float time){
  float t=time/filmClock;
  if(t<=0.)return vec3(0.);
  if(t>=rollDuration)return vec3(8.*PI,0.,0.);
  vec3 j=rampJet(t,shoulder)-rampJet(t-(rollDuration-shoulder),shoulder);
  return velocity*j*vec3(1.,1./filmClock,1./(filmClock*filmClock));
}
vec3 anglesAt(float time,int side){return side==0?vec3(0.):movement(time);}
'''+s[stop:]
# Keep the scene's A/B mouth IDs. Select exactly the periodic v4 throat used by pair II.
a=s.index(' if(kind==0){G.wt=');b=s.index(' // A common orthogonal',a)
s=s[:a]+''' if(kind<2){Quat Q=quats(1,f,G.m);G.wt=bodyAngular(Q.q,Q.t);G.ws=bodyAngular(Q.q,Q.s);G.wtt=bodyAngular(Q.q,Q.tt);G.wts=bodyAngular(Q.q,Q.ts);G.wss=bodyAngular(Q.q,Q.ss);}
'''+s[b:]
s=sub(s,'pair==0?1.+abs(G.m.x)*abs(G.f.y):pair==1?1.+PI*abs(G.f.y):1.','pair<2?1.+PI*abs(G.f.y):1.')
s=sub(s,".90/55,0.,0.,2.","(8*Math.PI/(768/60))/55,0.,0.,2.")
s=sub(s,'window.fieldFrame=(k,diagnostic=0)=>{\n  const w=960,h=1080;', 'window.fieldFrame=(k,w,lensMix,diagnostic=0)=>{\n  const h=1080;')
s=sub(s,"f('uFov',Math.tan(52*Math.PI/360));f('uTime',k/60*55+z);","const narrow=Math.tan(33*Math.PI/360),wide=Math.tan(52*Math.PI/360);\n  f('uFov',wide*Math.pow(narrow/wide,lensMix));f('uTime',(k-226)/60*55+Math.hypot(3.4-x,z-.75));")
(w/'field.html').write_text(s,'utf8')
page='<!doctype html><meta charset=utf-8><iframe src="../chapter-five-dirac-belt/desk.html" id="desk"></iframe><iframe src="field.html" id="field"></iframe><script>'+(w/'composite.js').read_text('utf8')+'</script>'
(w/'scene.html').write_text(page,'utf8')
r=(old/'render.cjs').read_text('utf8').replace('length:1562','length:1033')
# After the acceleration/light travel period, two more turns have exactly the
# same metric, including its time derivatives and all valid ray histories.
r=sub(r," fs.writeFileSync(f,Buffer.from", """ const twin=i-384;
 if(i>=820 && i<=974 && fs.existsSync(path.join(out,'f'+String(twin).padStart(4,'0')+'.jpg'))){
   fs.copyFileSync(path.join(out,'f'+String(twin).padStart(4,'0')+'.jpg'),f);continue;
 }
 fs.writeFileSync(f,Buffer.from""")
(w/'render.cjs').write_text(r,'utf8')
e=(old/'encode.py').read_text('utf8').replace('range(1562)','range(1033)')
e=re.sub(r'^clips = .*$', 'clips = '+repr([(a-first,b-a,title) for a,b,title in clips]),e,flags=re.M)
(w/'encode.py').write_text(e,'utf8')
j=(w.parent/'chapter-five-winding-return/install.jsx').read_text('utf8').replace('chapter-five-winding-return',w.name)
j=sub(j,'第五节_双门异速与孔道累计缠绕_A门特写.mp4','第五节_狄拉克纽带与方块两圈复原.mp4')
j=sub(j,'a===67194&&b===67871','a===68123&&b===68822')
j=sub(j,'a<68123&&b>67871','a<69855&&b>68822')
j=sub(j,'pos/T>=67871&&pos/T<68123?pos:String(67919*T)','pos/T>=68822&&pos/T<69855?pos:String(68915*T)')
j=re.sub(r'var edits=\[.*?\];','var edits='+json.dumps([[a,b,title+'.mp4'] for a,b,title in clips],ensure_ascii=False)+';',j)
(w/'install.jsx').write_text(j,'utf8')
pr=(old/'proof.jsx').read_text('utf8').replace(old.name,w.name).replace('66309+','68822+')
(w/'proof.jsx').write_text(re.sub(r'frames=\[.*?\]','frames=[-1,0,48,130,198,225,226,325,432,624,835,1032]',pr),'utf8')
v=(w.parent/'chapter-five-winding-return/verify.py').read_text('utf8').replace('cuts=(67871,68123)','cuts=(68822,69048,69855)').replace('[-1,0,24,48,251]','[-1,0,48,130,198,225,226,325,432,624,835,1032]').replace('chapter-five-winding-focus-a/delivery/f1561.jpg',prev.name+'/delivery/f0950.jpg')
(w/'verify.py').write_text(v,'utf8')
