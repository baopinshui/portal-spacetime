const fs=require('fs'),vm=require('vm'),path=require('path');
const s=fs.readFileSync(process.argv[2]||'tmp/weyl-unified/test.html','utf8');
globalThis.window=globalThis;globalThis.sceneMath={rgb:()=>[1,1,1]};
vm.runInThisContext([...s.slice(s.indexOf('<script>/* Exact atlas'),s.indexOf('<script>/* UI and WebGL2 host')).matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).join('\n'));
vm.runInThisContext(s.slice(s.indexOf('function passagePreset('),s.indexOf('function updatePassageStatus('))+s.slice(s.indexOf('function scaleScene('),s.indexOf('function updateScaleFields(')));
function build(d){const g=new PortalGeometry({...d.params,mouths:d.mouths});ProperPortal.validate(g);return g}
function run(key,d=passagePreset(key)){
 let g;try{g=build(d)}catch(e){console.log(key,e.message);return}
 const p=g.proper;
 console.log(key,p.passage,p.cuts?.map(c=>c?.h));
 if(!p.cuts)return;
 let pass=0,fail=0,max=0,trans=0,rims=0;
 let seed=32425;const rand=()=>((seed=seed*16807%2147483647)/2147483647-.5);
 for(let i=0;i<500;i++){
 const q=[d.mouths[0].center[0]+4.8*rand(),rand()*2,-.9],K=[i%2?-1:0,rand()*.4,rand()*.4,1],t=20*rand(),L=2.15,st={chart:0,q};
 if(g.mouths.some((m,j)=>{const [x,y,z]=g.localPoint(j,q,t),r=Math.hypot(x,y);return (!p.cuts[j]||r>=g.R)&&Math.hypot(Math.max(0,r-g.R),z)<g.a}))continue;
 const r=g.advance4(st,t,K,L,[[1,0,0,0]]);
 const j=g.advance4(r.state,r.time,r.k.map(x=>-x),L,r.vectors);
 const e=Math.max(...j.state.q.map((v,i)=>Math.abs(v-q[i])),Math.abs(j.time-t),Math.abs((j.state.ruler||1)-1),Math.abs(j.vectors[0][0]-1),...j.k.map((v,i)=>Math.abs(v+K[i])));
 max=Math.max(max,e);trans+=r.transitions;
 if(!r.ok||!j.ok||e>.01){if(!fail)console.log('fail',i,e,JSON.stringify({q,K,t,r,j}).slice(0,900));fail++}else pass++;
 if(r.iterations>10)rims++;
 }
 console.log({pass,fail,max,trans,rims});
}
for(const k of ['probe','pairs','weyl'])run(k);
const probe=passagePreset('probe');probe.mouths.forEach(m=>delete m.motion);probe.mouths[1].center=[0,0,1.65];run('static',probe);
const pairs=passagePreset('pairs');pairs.mouths[1].weylScale=.7;pairs.mouths[2].weylScale=.36;run('two w',pairs);
const oblique=passagePreset('pairs');oblique.mouths[2].velocity=[.04,0,.18];run('oblique',oblique);
const pulse=passagePreset('pairs');pulse.mouths[0].pulse=pulse.mouths[1].pulse={amplitude:.08,period:15,phase:0};run('pulse',pulse);
const tilt=passagePreset('pairs');tilt.mouths[0].motion={mode:'loop',keys:[0,1,0,-1,0].map((v,i)=>({tau:2*i,a:[0,0,0],omega:[0,.075*v,0]}))};tilt.mouths[1].motion=structuredClone(tilt.mouths[0].motion);run('tilt',tilt);
