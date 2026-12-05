const fs=require('fs'),path=require('path'),assert=require('assert/strict'),{createRequire}=require('module'),root=process.cwd(),req=createRequire(path.join(root,'tests/units-elastic.cjs')),src=fs.readFileSync('tests/units-elastic.cjs','utf8').split('let base=D.getState()')[0],{c,D}=Function('require','__dirname',src+';return {c,D}')(req,path.join(root,'tests'));
const doc=JSON.parse(fs.readFileSync('examples/上下双门_三秒迎面碰撞/三秒_上下双门.json')),sh=doc.timeline.shots[0];
D.setScene(doc.scene); const g=D.geometry,C=c.PortalStudioCore,tr=D.proper.tracks[1],A=g.mouths[0].center,T0=doc.scene.camera.coordinateTime;
for(const x of [0,-.7,-1.5,-2.2])for(const z of [3.4,4.3,5.25]){const h=10.45,endZ=4.315;let min=100;
for(let i=0;i<=956;i++){const u=i/956,t=u*11.95,p=[x*(1-u),h*(1-u),1.25+z*(1-u)+endZ*u],q=g.localEvent(1,3.35+t,p).q;min=Math.min(min,Math.hypot(Math.max(0,Math.hypot(q[0],q[1])-g.R),q[2])-g.a);}
console.log(x,z,min.toFixed(3));}