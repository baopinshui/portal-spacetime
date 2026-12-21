const fs=require('fs'),path=require('path'),{D,c}=require('../../tests/units-elastic.cjs');
const file=n=>path.join(__dirname,n),times=JSON.parse(fs.readFileSync(file('transport-times.json')));
const scene=JSON.parse(fs.readFileSync('视频输出/新度规高精度/08_rel_flip_edge_far_entry.scene.json','utf8'));
scene.camera.state.q=[2.64,1.04,-.83];scene.camera.forward=[.36,-1.04,.83];scene.camera.coordinateTime=-3;scene.camera.properTime=-3;D.setScene(scene);
let result={};
for(const tau of times){
 let remaining=tau-D.camera.properTime;
 while(remaining>1.e-10){
  D.camera.update(Math.min(remaining,1/120),{thrust:[0,0,0],roll:0});if(D.camera.frozen)throw Error(D.camera.lastError);remaining=tau-D.camera.properTime;
 }
 result[tau.toFixed(9)]=c.PortalStudioCore.snapshot(D.camera);
}
fs.writeFileSync(file('exact-events.json'),JSON.stringify(result));
