const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
const context=vm.createContext({});
for(const name of ['core','diagram'])vm.runInContext(fs.readFileSync(path.join(__dirname,'../studio',name+'.js'),'utf8'),context);
const D=context.PortalDiagram,near=(a,b)=>assert(Math.abs(a-b)<1e-9,`${a} != ${b}`);
for(const params of [{R:2,a:.1,h:.05702},{R:2,a:.16,h:1.2},{R:100,a:.01,h:.02}]){
  const {R,a,h}=params,L=D.layout(params),mesh=D.surfaces(params);
  for(const x of [0,R*.5,R,R+a,R+a+L.extension])near(L.restore(L.shorten(x)),x);
  near(L.shorten(R+a)-L.shorten(R),a); // Rim geometry retains its local scale.
  if(R>4*Math.max(a,h))assert(L.shorten(R)<3*Math.max(a,h));
  for(const layer of [-1,1])for(const point of [[R*.5,100,layer*h],[100,-100,layer*h],[R*.3,a+.01,layer*h]]){
    const p=D.boundMarker(point,params),distance=Math.hypot(Math.max(0,p[0]-R),p[1]);
    near(p[2],layer*h);assert(distance<=a+L.extension+1e-9);
    if(Math.hypot(Math.max(0,point[0]-R),point[1])>a+L.extension)near(distance,a+L.extension);
    const rect={x:0,y:0,w:240,h:180},P=D.project(mesh.left,rect,{warp:L.warp,target:L.target,eye:[3,-6,3.2]});
    const projected=P(p);assert(projected[0]>0&&projected[0]<240&&projected[1]>0&&projected[1]<180);
  }
  const cap=a+L.extension;
  const before=D.boundMarker([R,cap-1e-8,h],params),after=D.boundMarker([R,cap+1e-8,h],params);
  assert(Math.hypot(...before.map((v,i)=>v-after[i]))<2e-8);
  // Extension joins the rim at both physical sheets and includes its outer edge.
  for(const z of [-h,h])for(const y of [a,cap])assert(mesh.left.flat().some(p=>Math.abs(p[0]-R)<1e-9&&Math.abs(p[1]-y)<1e-9&&Math.abs(p[2]-z)<1e-9));
  const actual={left:[0,0,h],right:[0,0,h]};
  assert.deepStrictEqual(Array.from(D.state({keys:[{t:0,target:[1,2,3]}]},0,actual,params).target),[1,2,3]);
}
const g={R:2,a:.3,h:.12,mouths:[{},{}],localPoint:(i,q)=>[q[0]-(i?10:-10),q[1],q[2]]};
const mark=x=>D.marker({state:{chart:0,q:[x,0,4]},coordinateTime:0},g);
near(mark(0).opacity,0);assert(mark(-3).left[2]<0&&mark(3).left[2]>0);
assert(mark(-.1).opacity<mark(-.5).opacity&&mark(.1).opacity<mark(.5).opacity);
near(mark(-.5).opacity,mark(.5).opacity);near(mark(-3).opacity,1);near(mark(3).opacity,1);
near(D.state(null,0,mark(0),g).markerOpacity,0);
near(D.state({keys:[{t:0,marker:[0,0,0]}]},0,mark(0),g).markerOpacity,1);
console.log('PASS: compressed geometry, edge markers, deterministic midpoint fade-out/in and independent authored marker');

assert.equal(D.singularLines({R:2,a:.3,h:.12}).length,0);
for(const params of [{R:2,a:.16,h:1.2},{R:.5,a:.06,h:2.4}]){
 const lines=D.singularLines(params);assert.equal(lines.length,params.h>params.R+params.a?4:2);
 for(const line of lines)for(const [x,y,z] of line.points){
  const b=params.a-Math.sqrt(Math.max(0,params.h**2-z*z));
  if(line.color==='#ffe177'){near(y,0);near(b,0);assert(x>=0&&x<=params.R);}
  else {near(x,0);near(y*y+params.R**2,b*b);}
 }
}
console.log('PASS: b=0 / A=0 indicator geometry and nonintersecting default');

// Selection uses simultaneous exterior distances, not portal routes or
// Lorentz-stretched distances measured in different mouth rest frames.
const multi={R:2,a:.3,h:.12,mouths:[{center:[0,0,0]},{center:[1000,0,0]},{center:[20,0,0]},{center:[30,0,0]}],
 localPoint:(i,q)=>q.map((v,j)=>v-multi.mouths[i].center[j])};
const camera={state:{chart:0,q:[21,0,4]},coordinateTime:0};
assert.equal(D.marker(camera,multi).pair,1);assert.equal(D.marker(camera,multi,0).pair,0);
assert.equal(D.marker({...camera,state:{chart:1,pair:1,q:[0,0,0]}},multi).pair,1);
near(D.marker({...camera,state:{chart:1,pair:1,q:[0,0,0]}},multi,0).opacity,0);
multi.mouths[2].velocity=[.8,0,0];multi.mouths[3].velocity=[.8,0,0];
assert.equal(D.marker({...camera,coordinateTime:100},multi).pair,0);
multi.localPoint=(i,q)=>i<2?[10000,0,0]:[0,0,1];
assert.equal(D.marker({...camera,coordinateTime:100},multi).pair,0);
const colors=D.surfaces({R:2,a:.3,h:.12}).left;
for(const layer of [-.12,.12])for(const side of [-1,1]){
 const face=colors.find(p=>p.every(v=>v[0]<2&&Math.abs(v[2]-layer)<1e-9&&v[1]*side>=.3-1e-9));
 assert(face,'Missing exterior sheet');assert.deepStrictEqual(Array.from(face.color),side<0?[255,133,9]:[6,117,255]);
}
assert(D.marker({...camera,state:{chart:1,pair:0,q:[0,0,0]}},multi).left[1]<0);
assert(D.marker({...camera,state:{chart:2,pair:0,q:[0,0,0]}},multi).left[1]>0);
console.log('PASS: fixed/nearest pair, simultaneous exterior distance, foreign-throat marker and matching face colors');

for(const params of [{R:2,a:.3,h:.12},{R:2,a:.16,h:1.2}]){
 const labels=D.sheetLabels(params);assert.equal(labels[0].text,'A');assert.equal(labels[1].text,'B');near(labels[0].point[2],-params.h);near(labels[1].point[2],params.h);for(const label of labels)D.boundMarker(label.point,params).forEach((v,i)=>near(v,label.point[i]));
}
console.log('PASS: A/B annotations stay on their corresponding exterior sheets');
