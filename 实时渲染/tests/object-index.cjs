const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
const html=fs.readFileSync(path.join(__dirname,'../portal_realtime_v3_3.html'),'utf8');
const c=vm.createContext({console,Blob,TextEncoder});for(const m of [...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).slice(0,-1))vm.runInContext(m[2],c);
vm.runInContext(html.match(/function buildObjectIndex\(segments\)\{[\s\S]*?\n\}/)[0],c);
const segments=[];
for(let pair=0;pair<8;pair++)for(const chart of [0,1,2])for(const type of ['box','sphere','arrow','portalLabel']){
 const o={id:'test',type,chart,pair,position:[3,-2,4],time:15,proper:0,velocity:[.3,.2,.1],angles:[21,-17,41],size:[.7,.1,.4],color:[1,1,1]};
 const frame=c.ClockWorldlines.makeInitial(o);segments.push({...o,...frame,properMin:-3,properMax:5,periodRotation:[0,0,1,Math.PI/7]});
}
// An unbounded plane must disable spatial rejection for its chart.
segments.push({...segments[0],type:'plane',chart:0});
const ix=c.buildObjectIndex(segments);for(let group=0;group<17;group++){
 const expected=segments.map((s,i)=>[s,i]).filter(([s])=>(s.chart===0?0:s.chart+2*s.pair)===group).map(([,i])=>i),actual=[];
 for(let i=ix.heads[group];i<segments.length;i=ix.next[i]){actual.push(i);assert(actual.length<=segments.length,'cyclic index');}
 assert.deepStrictEqual(actual,expected,'row order and chart membership');
}
for(const s of segments){if(s.type==='plane')continue;const group=s.chart===0?0:s.chart+2*s.pair;
 for(const tau of [-3,0,5])for(let lap=-4;lap<=4;lap++){
  const E=c.PortalGluing.repeatFrame(s.E,s.periodRotation,lap);
  for(let corner=0;corner<8;corner++){
   let local=s.size.map((v,i)=>v*((corner>>i)&1?1:-1));
   if(s.type==='sphere')local=local.map(v=>v/Math.hypot(...local)*s.size[0]);
   for(let axis=0;axis<3;axis++){
    const p=s.O[axis+1]+s.U[axis+1]*tau+E.reduce((a,e,i)=>a+e[axis+1]*local[i],0);
    assert(p>=ix.lower[group*3+axis]&&p<=ix.upper[group*3+axis],'material event outside conservative bound');
   }
  }
 }
}
for(let axis=0;axis<3;axis++){assert(ix.lower[axis]<-1e18);assert(ix.upper[axis]>1e18);}
const empty=c.buildObjectIndex([]);assert(Array.from(empty.heads).every(x=>x===0));
console.log('PASS: all eight pairs, stable chart lists, anisotropic spheres, boosted rotating material bounds, unbounded planes and empty charts');
