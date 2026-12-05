const fs=require('fs'),path=require('path'),{createRequire}=require('module'),root=process.cwd(),req=createRequire(path.join(root,'tests/units-elastic.cjs')),src=fs.readFileSync('tests/units-elastic.cjs','utf8').split('let base=D.getState()')[0],{c,D}=Function('require','__dirname',src+';return {c,D}')(req,path.join(root,'tests'));
const folder=path.join(root,'examples','向右跟拍_B入A出碰撞'),doc=JSON.parse(fs.readFileSync(path.join(folder,'跟拍_吞入出射与相撞.json'),'utf8')),shot=doc.timeline.shots[0],g=(D.setScene(doc.scene),D.geometry),core=c.PortalStudioCore;
function clearance(path,t){const q=core.path(path,t).position,T=doc.scene.camera.coordinateTime+t,b=g.localEvent(1,T,q).q;
 return Math.hypot(Math.max(0,Math.hypot(b[0],b[1])-g.R),b[2])-g.a;}
function audit(keys){let min=1e5,closest,near=[],negative=0;for(let f=0;f<1181;f++){const t=f/60,d=clearance(keys,t);if(d<min){min=d;closest=t;}if(d<0){near.push(t);negative++;}}return {min,closest,negative,inside:[near[0],near.at(-1)]};}
const keys=shot.camera.path;
console.log('original',audit(keys));for(const t of [3,4,5,5.4167,6,7,8,9,10,11,12,13,14,15]){const T=doc.scene.camera.coordinateTime+t,q=core.path(keys,t).position,loc=g.localEvent(1,T,q);console.log(t,clearance(keys,t),loc.q.map(x=>x.toFixed(2)),q.map(x=>x.toFixed(2)));}
module.exports={clearance,audit,keys,doc,folder,core,g,root};
