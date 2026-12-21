const fs=require('fs'),cp=require('child_process'),vm=require('vm');process.chdir(__dirname);globalThis.window=globalThis;globalThis.sceneMath={rgb:()=>[1,1,1]};
const scene='../../examples/weyl-flight/src/';
const special=process.argv.includes('movie');
let code=cp.execFileSync('python',['-B',scene+'build.py','cpu'],{encoding:'utf8',maxBuffer:3e6});
if(!special){
 const s=fs.readFileSync('../../portal_realtime_v3_3.html','utf8');
 code=[...s.slice(s.indexOf('<script>/* Exact atlas'),s.indexOf('<script>/* UI and WebGL2 host')).matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).join('\n')+'\n'+fs.readFileSync(scene+'scene.js','utf8');
 code=code.replace('if(st.chart===0){const hit=this.mouths.map((_,i)=>{if(p.thin', "if(st.chart===0){if(this.capture&&!this.capture(st,time,k,unit))return out(true,'cutoff');const hit=this.mouths.map((_,i)=>{if(p.thin")
}
code=code.replace('if(!hit)break;if(hit.kind)','if(!hit)break;this.happened?.(hit,st,time,k);if(hit.kind)');
vm.runInThisContext(code);
const cfg=(c,t)=>{
 const doc=flight(c);if(!special){delete doc.mouths[1].pulse;doc.mouths[1].weylScale=.5}
 const g=new PortalGeometry({...doc.params,mouths:doc.mouths});ProperPortal.validate(g);return {c,t,g,p:position(t)}
};
const a=cfg(1.5,100/60),b=cfg(30,269/60);
function analyse({c,t,g,p},x,y,opt={}){
 let h=[],starts=[],ends=[],step=0,reason='',tangent;
 const f=p.yaw*Math.PI/180,u=(x+.5-960)*Math.tan(111*Math.PI/360)/960,v=(539.5-y)*Math.tan(111*Math.PI/360)/960,s=Math.hypot(1,u,v);
 const ray=[-1,(-Math.cos(f)-Math.sin(f)*u)/s,v/s,(Math.sin(f)-Math.cos(f)*u)/s];
 const cutoff=opt.limit||64;
 g.happened=(hit,st,tm,k)=>{
  const i=hit.i,m=g.localEvent(i,tm,st.q),b=i?.5:1,ax=(i?-1:1)*m.q[2]/b,rad=Math.hypot(...m.q.slice(0,2))/b,t=m.time/b;
  h.push((i?'B':'A')+(hit.kind||'x'));ends.push([h.at(-1),tm,...st.q.slice(),t,ax,rad]);
 };
 g.capture=(st,tm,k,unit,done)=>{
  if(done)return true;const energy=-k[0]/unit**2;
  const n=Math.hypot(...k.slice(1));let z=[tm,...st.q,...k.slice(1).map(v=>v/n),energy];starts.push(z);tangent=k.map(v=>v/unit**2);
  if(energy>=cutoff||energy<=1/cutoff){reason='freq';return false}
  if(++step>64){reason='loop';return false}
  return true;
 };
 const r=g.advance4({chart:0,q:p.q},c*t,ray,opt.max||1e6);
 return {x,y,n:r.transitions,t:starts.length,ok:r.ok,reason:reason||r.reason,h:h.join(','),end:starts.at(-1),energy:starts.at(-1)[7],ray,starts,ends,tangent};
}
module.exports={a,b,cfg,analyse};
if(require.main===module){
 const run=(v,x,y=539)=>{
 const r=analyse(v,x,y);console.log(x,y,r.h,r.reason,r.energy.toFixed(6),r.ok);
 if(process.argv.includes('detail'))for(let i=0;i<r.starts.length;i++){console.log(' ',r.starts[i].map(x=>x.toFixed(5)).join(' '),'→',r.ends[i]?.map((v,k)=>k?v.toFixed(5):v).join(' ')||'end')}
 };
 const arr=process.argv.slice(2).filter(x=>!['movie','detail'].includes(x));if(arr.length)for(const s of arr){const [i,x,y='539']=s.split(',');run(i==='a'?a:b,+x,+y)}
 else{
 for(const x of [554,555,556,557,558,559,580,625,687,688,689,690,691,692,693,716,843,844,845,846,847,848])run(a,x);
 for(const x of [220,223,224,230,237,248,255,270,290,303,304,305,306,327])run(b,x);for(const [x,y] of [[248,503],[546,249],[609,326],[888,176],[373,115]])for(let q=-1;q<=1;q++)run(b,x+q,y)
 }
}
