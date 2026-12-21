const fs=require('fs'),path=require('path'),os=require('os'),vm=require('vm');
const scene=JSON.parse(fs.readFileSync('C:/Users/bcy00/Downloads/portal_scene (1).json','utf8'));
for(const [version,file] of [['old',path.join(os.tmpdir(),'portal-before-multipair.html')],['current',path.join(__dirname,'../portal_realtime_v3_3.html')]]){
 const c=vm.createContext({console,Blob,TextEncoder,performance});
 const scripts=[...fs.readFileSync(file,'utf8').matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).map(m=>m[2]);for(const code of scripts.slice(0,-1))vm.runInContext(code,c);
 for(const count of version==='old'?[2]:[2,4])for(const rate of [1,100]){
  const g=new c.PortalGeometry({...scene.params,mouths:scene.mouths.slice(0,count)}),camera=new c.PortalCamera(g,scene.camera.state);
  Object.assign(camera,{mode:'static',coordinateTime:scene.camera.coordinateTime,properTime:scene.camera.properTime,U:scene.camera.U,E:scene.camera.E,speed:scene.camera.speed});
  let calls=0;const hit=g.intersectMouth4;g.intersectMouth4=function(...args){calls++;return hit.apply(this,args)};
  const steps=Math.ceil(rate*2),dt=rate/60/steps,input={thrust:[0,0,0],roll:0},times=[];
  for(let i=0;i<70;i++){const start=performance.now();for(let j=0;j<steps;j++)camera.update(dt,input);if(i>=10)times.push(performance.now()-start);}
  times.sort((a,b)=>a-b);console.log({version,mouths:count,rate,substepsPerFrame:steps,mouthTestsPerFrame:calls/70,medianMS:times[30],meanMS:times.reduce((a,b)=>a+b)/60});
 }
}
