const fs=require("fs"),vm=require("vm"),assert=require("node:assert/strict");
const h=fs.readFileSync("../../portal_realtime_v3_3.html","utf8");
const read=f=>JSON.parse(fs.readFileSync(f,"utf8"));
const t=read("take.json"),p=read("../chapter-eight-soft-turn/v33-724.json"),[A,B]=p.mouths;
const R={};vm.createContext(R);
function load(start,end){
 const a=h.indexOf(start),b=h.indexOf(end,a);assert(a>=0&&b>a);
 vm.runInContext(h.slice(a,b),R)
}
load("const PortalScale=(()=>","globalThis.PortalScale=PortalScale;");
load(h.slice(h.indexOf('<script id="studio-gluing">')+27).trimStart().slice(0,85),"</script>");
load("/* Exact inertial finite-body worldtubes","</script>");
const C=R.ClockWorldlines,G={...p.params,mouths:p.mouths};
const cross=(x,y)=>[x[1]*y[2]-x[2]*y[1],x[2]*y[0]-x[0]*y[2],x[0]*y[1]-x[1]*y[0]];
let signedErr=0,drift=0,skew=0,err=0,tests=0;
for(const f of t.frames.flatMap(o=>o.samples||[o])){
 const b=f.rest==="B",v=f.rest?[0,0,0]:f.velocity;
 const obj={...t.cube,position:f.location||t.cube.position,velocity:v,size:t.cube.size.map(x=>x*(b?.5:1)),angles:b?t.arrivalAngles:t.cube.angles,time:(f.t0||0)*299792458,proper:((f.t0||0)+12)*299792458};
 const {segments:ss}=C.build(obj,G,{maxSegments:128});
 for(const [i,g] of ss.entries()){
  const m=b||(!g.chart&&i>0)?B:A;
  const loc=g.chart?g.O:C.localEvent(g.O,m),normal=g.chart?[0,0,1]:m.basis[2];
  drift=Math.max(drift,Math.hypot(loc[1],loc[2]));
  if(!g.chart){
   const expected=C.rotation(m===A?t.cube.angles:t.arrivalAngles);
   for(let j=0;j<3;j++)for(let r=0;r<3;r++)signedErr=Math.max(signedErr,Math.abs(g.E[j][1+r]-expected[j][r]));
  }
  const axis=g.E[2].slice(1),motion=g.U.slice(1);
  skew=Math.max(skew,Math.hypot(...cross(axis,normal)));
  if(Math.hypot(...motion)>0)err=Math.max(err,Math.hypot(...cross(axis,motion))/Math.hypot(...motion));
  tests++;
 }
 if(f.k===470)console.log(ss.map(f=>[f.chart,f.half[2],f.U.slice(1),f.E[2].slice(1)]));
}
console.log({tests,drift,skew,err,signedErr});assert(Math.max(drift,skew,err,signedErr)<1e-11);
