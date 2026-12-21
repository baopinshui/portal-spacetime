const result=await ev(async()=>{
 const d=portalDebug,c=d.camera;
 const next=()=>new Promise(resolve=>requestAnimationFrame(resolve));
 const key=(code,down)=>window.dispatchEvent(new KeyboardEvent(down?'keydown':'keyup',{code}));
 const shot=[5.3,1.08,-.45],dir=[-1,-.16,-.074],t=-13.98;
 d.setSettings({keySmoothing:0,rayMode:0,fov:79});weyl.seek(t);
 d.setCamera({chart:0,q:shot,forward:dir,coordinateTime:t,mode:'static'});c.speed=1.4;
 await next();await next();
 const ref=d.getState().camera;
 const marks=[];let stamp=0,trip=0,ee=0,clock=0,holder=0; 
 async function pass(code,target){
  key(code,true);
  for(let j=0;j<1000;j++){
   await next();const w=weyl.state();
   if(c.frozen)throw Error('frozen '+c.lastError);
   ee=Math.max(ee,c.tetradError());clock=Math.max(clock,Math.abs(w.referenceSeconds-t),Math.abs(c.properTime));
   if(c.transitions!==stamp){marks.push([c.transitions,w.chartScale,+c.beta.toFixed(5),+w.chartSeconds.toFixed(3),w.referenceSeconds]);stamp=c.transitions;}
   if(stamp===3&&code==='KeyW'&&!trip){
    key(code,false);trip++;
    const saved=d.getState().camera;await new Promise(r=>setTimeout(r,240));
    holder=[document.getElementById('wSlider').value,document.getElementById('wTime').textContent,document.getElementById('wZ').textContent,document.getElementById('hudTime').textContent];
    key(code,true);
   }
   if(c.transitions>=target&&c.state.q[0]*(code==='KeyW'?-1:1)>1.25)break;
  }
  key(code,false);await next();
 }
 await pass('KeyW',6);await pass('KeyS',12);
 const approach={frames:c.transitions,beta:c.beta,q:c.state.q.slice(),eqTime:c.coordinateTime,ref:weyl.state().referenceSeconds,error:c.lastError};
 const snap=d.getState().camera;
 key('Space',true);key('Space',false);await new Promise(r=>setTimeout(r,310));key('Space',true);key('Space',false);await next();
 const end=weyl.state();
 return {ee,marks,clock,approach,holder,timeAfterResume:end.referenceSeconds,tAfterResume:end.chartSeconds,err:d.gl.getError()};
});
console.log(JSON.stringify(result));fs.writeFileSync(path.join(here,'paused-pass.json'),JSON.stringify(result,null,2));if(result.err||result.clock>1.e-10||result.approach.frames!==12||result.approach.beta>1e-10)throw Error('invalid state');
