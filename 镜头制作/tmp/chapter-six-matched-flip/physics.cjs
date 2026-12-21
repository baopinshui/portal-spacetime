const fs=require('fs'),path=require('path'),vm=require('vm');
const html=fs.readFileSync(path.join(__dirname,'scene.html'),'utf8');
const env=vm.createContext({Blob,TextEncoder,structuredClone,performance,console});
for(const m of [...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).slice(0,-1))vm.runInContext(m[2],env);
const P=env.ProperPortal;
const audit=JSON.parse(fs.readFileSync(path.join(__dirname,'delivery/scene.json'),'utf8'));
let maxError=0;
for(const sample of audit.samples.filter(s=>s.k>=1240)){
  const local=sample.localControls.a,zero=[0,0,0],rest={a:zero,w:zero,ad:zero,wd:zero},acc={...rest,a:local};
  const u=sample.beta,axis=sample.normal,unit=axis.map(x=>-x/Math.hypot(...axis));
  const beta=P.dot(u,unit),gamma=1/Math.sqrt(1-beta*beta);
  for(const side of [0,1])for(const point of [[.6,-.4,0],[-1.3,.2,0]])for(const k of [[1,0,0,1],[1,0,0,-1],[1,.6,0,.8],[1.25,0,0,.75]]){
    const moving=P.thinScatter([rest,acc],side,point,k),coast=P.thinScatter([rest,rest],side,point,k);
    if(moving.reflected||moving.target!==1-side)throw Error('Unexpected reflection');
    maxError=Math.max(maxError,...moving.k.map((v,i)=>Math.abs(v-coast.k[i])));
    if(side===0 && k[0]===1 && k[3]===1){
      const lab=gamma*(moving.k[0]-beta*moving.k[3]);
      maxError=Math.max(maxError,Math.abs(lab-Math.sqrt((1+beta)/(1-beta))));
    }
  }
}
if(maxError>1e-10)throw Error('Thin momentum and Doppler comparison: '+maxError);
console.log('Normal acceleration versus instantaneous inertial case, max error',maxError);
