const fs=require('fs'),vm=require('vm'),path=require('path');
const s=fs.readFileSync(process.argv[2]||path.join(__dirname,'../../portal_realtime_v3_3.html'),'utf8');
const assert=require('node:assert/strict');
globalThis.window=globalThis;globalThis.sceneMath={rgb:()=>[1,1,1]};
vm.runInThisContext([...s.slice(s.indexOf('<script>/* Exact atlas'),s.indexOf('<script>/* UI and WebGL2 host')).matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).join('\n'));
vm.runInThisContext(s.match(/^const defaultView=.*$/m)[0]);
vm.runInThisContext(s.slice(s.indexOf('function passagePreset('),s.indexOf('function updatePassageStatus('))+s.slice(s.indexOf('function scaleScene('),s.indexOf('function scaleNavigation(')));
vm.runInThisContext(s.slice(s.indexOf('function coaxialScene('),s.indexOf('const defaultMarker=')));
function build(d){const g=new PortalGeometry({...d.params,mouths:d.mouths});ProperPortal.validate(g);return g}
function run(key,d=passagePreset(key)){
 const g=build(d),p=g.proper;
 assert.ok(p.cuts,key);
 let pass=0,max=0,trans=0;
 let seed=32425;const rand=()=>((seed=seed*16807%2147483647)/2147483647-.5);
 for(let i=0;i<500;i++){
 const q=[d.mouths[0].center[0]+4.8*rand(),rand()*2,-.9],K=[0,rand()*.4,rand()*.4,1],t=20*rand(),L=2.15,st={chart:0,q};
 // Past-directed null, spacelike and timelike tangents on the same test beam.
 K[0]=[0,-Math.hypot(...K.slice(1)),Math.hypot(1,...K.slice(1))][i%3];
 if(g.mouths.some((m,j)=>PortalPassage.removed(g,j,q,t,g.localPoint(j,q,t))))continue;
 const r=g.advance4(st,t,K,L,[[1,0,0,0]]);
 const j=g.advance4(r.state,r.time,r.k.map(x=>-x),L,r.vectors);
 const e=Math.max(...j.state.q.map((v,i)=>Math.abs(v-q[i])),Math.abs(j.time-t),Math.abs((j.state.ruler||1)-1),Math.abs(j.vectors[0][0]-1),...j.k.map((v,i)=>Math.abs(v+K[i])));
 max=Math.max(max,e);trans+=r.transitions;
 assert.ok(r.ok&&j.ok&&j.state.chart===0&&e<.001,[key,i,e,r.reason,j.reason].join(' '));pass++;
 }
 assert.ok(pass>470&&trans>150);
 console.log(key,JSON.stringify({pass,max,trans}));
}
for(const k of ['probe','pairs','weyl'])run(k);
const probe=passagePreset('probe');probe.mouths.forEach(m=>delete m.motion);probe.mouths[1].center=[0,0,1.65];run('static',probe);
const pairs=passagePreset('pairs');pairs.mouths[1].weylScale=.7;pairs.mouths[2].weylScale=.36;run('two w',pairs);
const oblique=passagePreset('pairs');oblique.mouths[2].velocity=[.04,0,.18];run('oblique',oblique);
const pulse=passagePreset('pairs');pulse.mouths[0].pulse=pulse.mouths[1].pulse={amplitude:.08,period:15,phase:0};run('pulse',pulse);
const tilt=passagePreset('pairs');tilt.mouths[0].motion={mode:'loop',keys:[0,1,0,-1,0].map((v,i)=>({tau:2*i,a:[0,0,0],omega:[0,.075*v,0]}))};tilt.mouths[1].motion=structuredClone(tilt.mouths[0].motion);run('tilt',tilt);


const multi=passagePreset('weyl'),copy=structuredClone(multi.mouths);
copy.forEach(m=>m.center[0]+=12);multi.mouths.push(...copy);
assert.equal(build(multi).proper.passage.groups.length,2);
const wrong=passagePreset('probe');delete wrong.mouths[1].motion;
assert.throws(()=>build(wrong),/不匹配/);
const collision=passagePreset('pairs');collision.mouths[2].center[1]=1.12;
assert.throws(()=>build(collision),/门框/);
const breathing=passagePreset('weyl');breathing.mouths[1].pulse={amplitude:.08,period:15,phase:0};
assert.throws(()=>build(breathing),/不匹配/);
assert.ok(!build(scaleScene()).proper.cuts);
console.log('simultaneous passages, exclusions, ordinary scene OK');

// Reference events in the common exterior, from the original axial demo.
// The saved interior view must transport its frame as well as its position.
const axisScene=coaxialScene(),axisGeometry=build(axisScene);
assert.equal(axisScene.objects.length,7);
assert.equal(axisGeometry.proper.passage.method,'flat-face-recut');
const inner=axisScene.settings.tour.views[4];
assert.equal(inner.camera.state.ruler,1/32);
for(const [x,y,expected,scale] of [
 [.4,.25,[-20.412570514275373,7.95899511697197,4.974371948107481,-14.771531020702714],2],
 [.82,.32,[-11,6.770672814969376,2.642213781451464,-6.7569180670358255],1]
]){
 const {U,E,state}=inner.camera,n=Math.hypot(x,y,1);
 const k=U.map((u,i)=>-u+(x*E[0][i]+y*E[1][i]+E[2][i])/n);
 const r=axisGeometry.advance4(state,inner.time,k,11,[]);
 assert.ok(r.ok&&r.state.chart===0);
 assert.equal(r.state.ruler??1,scale);
 assert.ok([r.time,...r.state.q].every((z,i)=>Math.abs(z-expected[i])<1e-9));
}
const near=axisScene.objects.find(o=>o.id==='近钟');
assert.equal(ClockWorldlines.build(near,axisGeometry).segments.length,1);
assert.throws(()=>ClockWorldlines.build({...near,position:[-2,0,0]},axisGeometry));
console.log('coaxial bookmarks, transported rays and clock clearance OK');
