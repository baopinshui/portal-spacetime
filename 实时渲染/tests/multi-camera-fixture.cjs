// A compact, external fixture for the generic compositor regression tests.
module.exports=source=>{
 const scene=JSON.parse(JSON.stringify(source)),origin=scene.camera.state.q,look=(p,q)=>{const d=p.map((x,i)=>x-q[i]);return [Math.atan2(d[0],d[2])*180/Math.PI,-Math.atan2(d[1],Math.hypot(d[0],d[2]))*180/Math.PI,0];},overview=look(origin,[-.5,0,-4]);
 const cameras=scene.mouths.slice(0,2).map((m,i)=>{
  const phase=Math.atan2(m.basis[2][0],m.basis[2][2])+(i?Math.PI:0),point=a=>m.center.map((x,j)=>x+[3.3*Math.sin(a),1.8,3.3*Math.cos(a)][j]),aim=m.center.map((x,j)=>x+(j===1?1.1:0)),near=point(phase);
  const path=[{t:0,position:origin,angles:overview},{t:3,position:origin,angles:overview},{t:8,position:near,angles:look(near,aim)}];
  for(let j=0;j<=48;j++){const p=point(phase+2*Math.PI*j/48);path.push({t:10+j/4,position:p,angles:look(p,aim),ease:'linear'});}
  path.push({t:24,position:near,angles:look(near,aim)},{t:30,position:origin,angles:overview},{t:32,position:origin,angles:overview});return {id:i?'door-b':'door-a',mode:'static',chart:0,fov:90,path};
 });
 return {version:'portal-studio-1',scene,timeline:{fps:60,width:1920,height:1080,shots:[{duration:32,cameras,diagram:{visible:false},layout:{keys:[{t:0,framing:0,dividerOpacity:0},{t:3,framing:0,dividerOpacity:1},{t:8,framing:1,dividerOpacity:1},{t:24,framing:1,dividerOpacity:1},{t:30,framing:0,dividerOpacity:1},{t:31,framing:0,dividerOpacity:0}]}}]}};
};
