// Ordinary scene documents. The bookmarks are initial conditions for the same
// observer integrator as interactive flight, including the two horizon rays.
function shot(name,q,target,fov,time,up=[0,1,0]){
 return {name,fov,time,camera:{mode:'static',state:{chart:0,q},forward:target.map((x,j)=>x-q[j]),up}};
}
function tour(doc,start,end,views,rate=1,hint=''){
 const first=views[0],c=doc.settings?.lightSpeed??1;
 doc.settings={...defaultView,lightSpeed:c,rayMode:0,rayMix:0,...doc.settings,fov:first.fov,
  timeScale:rate,tour:{start,end,views,rate,hint}};
 doc.camera={speed:2.4,acceleration:.7,...first.camera,coordinateTime:start*c,properTime:0};
 return doc;
}
function fallingScene(){
 // Born-rigid plateau. Each clock spans the same rapidity interval, with
 // c²/g = 25 m at the floor and 33 m at the ceiling. The smooth switch-off
 // is beyond the recorded flight. The upper mouth coasts away afterwards.
 const R=1.75,a=.3,mouths=[25,33].map((rho,i)=>{
  const n=i?-1:1;
  const keys=[[0,0],[.02,1],[1.21,1],[i?1.25:1.23,0]].map(([u,k])=>
    ({tau:u*rho,a:[0,0,n*k/rho],omega:[0,0,0]}));
  return {center:[0,rho-29,0],basis:[[n,0,0],[0,0,-1],[0,n,0]],velocity:[0,0,0],clock:0,
   motion:{mode:'once',reference:0,keys}};
 });
 const objects=scaleScene().objects.slice(0,1);
 objects[0].position=[0,-6,0];
 for(const [i,x] of [-4,4].entries()){
  const clock=scaleScene().objects[3];
  objects.push({...clock,id:'side'+i,name:'侧柱 '+(i+1),type:'box',position:[x,6,-2.5],size:[.42,13,.42],color:sceneMath.rgb(i?'#ff9c46':'#31e7fa')},
    {...clock,id:'ref'+i,name:'参照钟 '+(i+1),position:[x,0,0],size:[.6,.6,.6]});
 }
 const down=shot('自由下落',[0,0,0],[0,-1,0],92,0,[0,0,-1]);
 down.camera.mode='free';down.play=true;
 const up=shot('仰看上门',[0,0,0],[0,1,0],92,0,[0,0,1]);
 up.camera.mode='free';up.play=true;
 const doc=tour({params:{R,a,h:2*a/Math.PI},mouths,objects,settings:{lightSpeed:5}},0,10,
  [down,up,shot('侧看双门',[0,5,19],[0,5,0],65,0)],.65,
  '上下门相距 8 m，向上加速。自由相机反复下落，穿门间隔逐圈缩短。');
 doc.settings.tour.duration=8.75;
 return doc;
}
function filmScene(key){
 const doc=structuredClone(filmScenes[key]);
 if(key==='machine'){
  return tour(doc,229,405,[
   shot('擦身全景',[1,6,-7],[.4,.7,3.6],83),
   shot('擦过自己',[-5.9,3.6,-1],[-6,.9,4.1],68,240),
   shot('B 门吞入',[-12,3,-1],[-5.7,.7,5.4],69,371),
   shot('A 门出射',[1,2,-5],[6.5,.6,2],68,230)
  ],1,'金色时钟方块先从 A 飞出，擦过过去的自己，之后才被 B 扫入。');
 }
 if(key==='flip'){
  const mirror=doc.mirror;delete doc.mirror;
  return tour(doc,6.5,42,[
   shot('A 门翻转',[-8.9,.4,6.5],doc.mouths[0].center,71),
   shot('B 门回望',[5.1,4.6,-5.2],doc.mouths[1].center,69),
   {name:'棋盘球反射',camera:mirror,time:mirror.coordinateTime,fov:62},
   shot('双门全景',[1,6,13],[0,2,-4],82)
  ],1,'只有 A 绕直径翻转，角速度 0.31 rad/s。B 保持静止。');
 }
 if(key==='horizon'){
  const [A,B]=doc.mouths,omega=[0,1.16,0];
  doc.settings={shiftTraceEnabled:true,shiftTraceLimit:4096,shiftBWLimit:64};
  A.motion={mode:'loop',reference:0,keys:[{tau:0,omega},{tau:2*Math.PI/omega[1],omega}]};
  const point=(x,z)=>B.center.map((b,j)=>b+x*B.basis[0][j]+z*B.basis[2][j]);
  const fly=(name,x)=>{
   const q=point(x,-2),f=B.basis[2],v=.65,g=1/Math.sqrt(1-v*v);
   const s=shot(name,q,point(x,0),97,0);
   Object.assign(s.camera,{mode:'free',U:[g,...f.map(a=>g*v*a)],
    E:[[0,...B.basis[0].map(a=>-a)],[0,...B.basis[1]],[g*v,...f.map(a=>g*a)]]});
   s.play=true;return s;
  };
  return tour(doc,0,30,[
   shot('静止 B 门',point(0,-6),B.center,73),
   shot('翻转 A 门',[-9.9,2.85,8.52],A.center,69),
   fly('穿越视界',1.42),fly('蓝移侧入射',-1.42)
  ],.5,'A 以 1.16 rad/s 持续翻转。两条自由入射轨迹初速均为 0.65 c，蓝移侧会接近测地线终点。');
 }
 return doc;
}
function developedScene(delay){
 const doc=filmScene('cover');
 doc.settings={lightSpeed:299792458};
 const B=doc.mouths[1];
 B.development={delay,growth:11.95,duration:2.3,travel:2.1};
 const views=delay?[
  shot('沿列远望',[-17,4.4,12],[4,0,.2],76),
  shot('近端生长',[-20,4,14],[-6,0,0],76,34),
  shot('侧看门列',[-14,6,31],[6,0,0],81,60)
 ]:[
  shot('逐级等大',[-19,4.7,18],[-3,0,.2],68),
  shot('零级等大',[-13,3,11],[-6,0,.2],70,16),
  shot('向大门传播',[-35,13,54],[12,0,.2],68,57),
  shot('远景',[-100,44,164],[66,0,.2],65,115)
 ];
 if(!delay){
  views[2].camera.state.ruler=4;
  views[3].camera.state.ruler=8;
 }
 return tour(doc,delay?5:4,delay?90:132,views,delay?2:1,
  delay?'沿门列各级相差 18 秒，远端等大、等距。近端依次穿入、放大。':'相邻级的时标相差两倍。小门先长大，等大区逐级移向大门。');
}
