const fs=require('fs'),path=require('path'),{D,c}=require('../../tests/units-elastic.cjs');
let scene=JSON.parse(fs.readFileSync('视频输出/新度规高精度/08_rel_flip_edge_far_entry.scene.json','utf8'));
scene.camera.state.q=[2.64,1.04,-.83];scene.camera.forward=[.36,-1.04,.83];scene.camera.coordinateTime=-3;scene.camera.properTime=-3;D.setScene(scene);
let rows=[],prev=-1;
for(let i=0;i<=1420;i++){if(i)D.camera.update(1/120,{thrust:[0,0,0],roll:0});if(D.camera.frozen)throw Error(D.camera.lastError);
 const s=c.PortalStudioCore.snapshot(D.camera);rows.push(s);if(s.state.chart!==prev){console.log(i,s.coordinateTime,s.state,s.U);prev=s.state.chart;}}
fs.writeFileSync(path.join(__dirname,'transport.json'),JSON.stringify(rows));
