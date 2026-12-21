const fs=require('fs'),path=require('path'),assert=require('assert'),{c,D}=require('./units-elastic.cjs');
const folder=path.join(__dirname,'../examples/extended-results'),rows=[];
for(const file of fs.readdirSync(folder).filter(x=>x.endsWith('.scene.json'))){
 const name=file.replace('.scene.json',''),scene=JSON.parse(fs.readFileSync(path.join(folder,file),'utf8')),meta=JSON.parse(fs.readFileSync(path.join(folder,name+'.metadata.json'),'utf8'));
 D.setScene(scene);c.testMeta=meta;c.testScene=scene;c.hostEval('elasticValidateScene(testScene,testMeta)');
 const bad=structuredClone(scene);bad.mouths[1].motion.keys[0].omega[2]+=.001;c.badScene=bad;assert.throws(()=>c.hostEval('elasticValidateScene(badScene,testMeta)'),/不一致/);
 let max=0;
 for(const t of [-3,0,2,6])for(const ch of [0,1]){
  const q=[.2,-.1,ch===0?-.4:.4],L=Math.PI*.12/2,local=ch===0?[q[0],q[1],.3-L-q[2]]:[-q[0],q[1],.3+q[2]-L];
  const e=D.geometry.worldEvent(ch,t*meta.c,local);c.testQ=q;c.testT=t;c.testCh=ch;const world=c.hostEval('elasticWorld(testQ,testT,testCh,testMeta)');
  max=Math.max(max,...e.q.map((x,j)=>Math.abs(x-world[j])),Math.abs(e.time/meta.c-world[3]));
 }
 assert(max<1e-6,name+': '+max);assert.equal(scene.settings.transferEnabled,false);rows.push({name,maxWorldEventError:max});
}
fs.writeFileSync(path.join(__dirname,'artifacts/extended-coordinate-maps.json'),JSON.stringify(rows,null,2));console.log('PASS eight scene locks and coordinate maps',rows);
