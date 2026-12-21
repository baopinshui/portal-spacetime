const fs=require('fs'),vm=require('vm'),assert=require('assert');const html=fs.readFileSync(require('path').join(__dirname,'..','portal_realtime_v3_3.html'),'utf8');const scripts=[...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(x=>!/x-shader/.test(x[1])).map(x=>x[2]);for(const s of scripts)new Function(s);const ctx=vm.createContext({console});for(const s of scripts.slice(0,-1))vm.runInContext(s,ctx);const C=ctx.ClockWorldlines;const I=[[1,0,0],[0,1,0],[0,0,1]];const mouth=(center,velocity=[0,0,0])=>({center,velocity,basis:I,clock:0});const geom=(m)=>({R:2,a:.16,h:1.2,mouths:[m,mouth([100,100,100])]});const box={id:'test',name:'测试固定物体',type:'box',fixed:true,chart:0,position:[0,0,0],velocity:[0,0,0],angles:[0,0,0],size:[.5,.5,.5],time:0,proper:0,color:[1,0,0]};let count=0;const ok=(f)=>{f();count++},reject=(f)=>{assert.throws(f,/固定物体|固定/);count++};
ok(()=>assert.equal(C.build(box,geom(mouth([5,0,0]))).segments.length,1));
reject(()=>C.build(box,geom(mouth([0,0,0]))));
reject(()=>C.build(box,geom(mouth([0,0,10],[0,0,-.2]))));
reject(()=>C.build(box,geom(mouth([0,0,10],[0,0,.2]))));
ok(()=>C.build(box,geom(mouth([10,0,10],[0,0,-.2]))));
reject(()=>C.build({...box,velocity:[.1,0,0]},geom(mouth([5,0,0]))));
reject(()=>C.build({...box,chart:1},geom(mouth([5,0,0]))));
reject(()=>C.build(box,geom(mouth([0,0,.66]))));
ok(()=>C.build(box,geom(mouth([0,0,.661]))));
reject(()=>C.build({...box,angles:[37,22,10]},geom(mouth([0,0,10],[0,0,-.2]))));
console.log({syntaxScripts:scripts.length,collisionCases:count});

const swept=C.build({...box,fixed:false},geom(mouth([0,0,10],[0,0,-.2])));assert(swept.events.length>=2);assert(swept.segments.some(s=>s.chart===0&&Math.hypot(...s.U.slice(1))>.1));console.log('Ordinary stationary box swept through moving mouth: PASS',swept.events.length,'crossings',swept.segments.map(s=>({chart:s.chart,velocity:s.U.slice(1).map(v=>v/s.U[0])})));
