const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert'),html=fs.readFileSync(path.join(__dirname,'../portal_realtime_v3_3.html'),'utf8'),c=vm.createContext({console,Blob,TextEncoder});
for(const m of [...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).slice(0,-1))vm.runInContext(m[2],c);
c.params={R:2,a:.3,h:.12};c.geometry=new c.PortalGeometry({...c.params,mouths:Array.from({length:4},(_,i)=>({center:[i*10,0,0],basis:c.PortalStudioCore.basis(c.PortalStudioCore.quat([i*70,15,20])),velocity:[.15,.05,.1*i],clock:0}))});c.sceneMath={rgb:h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)/255)};
vm.runInContext(html.match(/function markerSegments\(\)\{[\s\S]*?\n\}/)[0],c);const segments=c.markerSegments(),near=(a,b)=>assert(Math.abs(a-b)<1e-9,`${a} != ${b}`);assert.equal(segments.length,12);
for(let i=0;i<4;i++){
 const group=segments.filter(s=>s.id==='marker'+i),label=group.find(s=>s.type==='portalLabel');assert.equal(group.filter(s=>s.type==='sphere').length,2);assert(label);assert.equal(label.style,i%2);assert(label.name.includes(i%2?'B':'A'));assert(label.size[2]<label.size[0]/3);
 const U=c.geometry.worldFour(i,[1,0,0,0]);label.U.forEach((x,j)=>near(x,U[j]));
 for(const time of [-100,0,100]){const q=label.O.slice(1).map((x,j)=>x+(time-label.O[0])*label.U[j+1]/label.U[0]),local=c.geometry.localEvent(i,time,q);local.q.forEach((x,j)=>near(x,j===1?c.params.R+c.params.a+.35*c.params.R:0));}
 label.color.forEach((x,j)=>near(x,group.find(s=>s.type==='sphere').color[j]));
 if(i%2)label.color.forEach((x,j)=>near(x,segments.find(s=>s.id==='marker'+(i-1)).color[j]));
}
assert.notDeepStrictEqual(Array.from(segments[0].color),Array.from(segments[6].color));console.log('PASS: two side spheres and one A/B label per mouth, thin pair-color plates, exact attachment to rotated/moving mouths');
