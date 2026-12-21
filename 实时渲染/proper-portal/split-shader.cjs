// Separate finite and zero thickness kernels before the driver sees them.
// Both are exact specializations; the thin program cannot enter a finite chart.
const prune=require('./prune-shader.cjs'),fs=require('fs'),path=require('path');
module.exports=function(source){
 const start=source.indexOf('void main(){'),prefix=source.slice(0,start),main=source.slice(start),thinCall='if(uParams.y==0.&&uParams.z==0.){if(!ptCross(q,v,rayTime,rayDT,rayScale,hitMouth)){singular=true;break;}events+=2;continue;}';
 if(!main.includes(thinCall))throw Error('Missing thin dispatch');
 // Removing the unused thin RK helper would otherwise change a blank line in
 // the finite kernel and needlessly invalidate its expensive driver cache.
 const finite=prune(prefix+main.replace(thinCall,'')).replace('Full time/position dependence remains.\n\n\n\n\n// Analytic','Full time/position dependence remains.\n\n\n\n\n\n// Analytic');
 const begin=main.indexOf('  for(int iter=0;iter<uBudget;iter++){'),end=main.indexOf('  if(done&&nearestRow>=0)');
 if(begin<0||end<0)throw Error('Missing ray loop');
 const loop=`  if(chart!=0)singular=true;
  for(int iter=0;iter<uBudget&&!singular;iter++){
    totalSteps=iter+1;
    if(!finite3(q)||!finite3(v)||!finite1(rayTime)||!finite1(rayDT)||!finite1(rayScale)){failed=true;break;}
    shadeK=vec4(rayDT,v);float ts=scene4(0,q,v,rayTime,rayDT);shadeDistance=ts;shadeLength=lengthRay;
    mouthUnresolvedDistance=FAR;float tp=FAR;int hitMouth=0;
    for(int m=0;m<uMouthCount;m++){float tm=pmHit(q,v,rayTime,rayDT,m,min(ts,tp));if(tm<tp){tp=tm;hitMouth=m;}}
    if(mouthUnresolvedDistance<FAR*.5&&mouthUnresolvedDistance<=min(ts,tp)){unresolvedMouth=true;break;}
    if(tp>=ts||tp>FAR*.5){if(nearestRow<0){col=sky(v);sourceEnergy=max(1.e-8,-rayDT*rayScale);}lengthRay+=ts<FAR*.5?ts:0.;done=true;break;}
    q+=v*tp;lengthRay+=tp;rayTime+=rayDT*tp;
    if(!ptCross(q,v,rayTime,rayDT,rayScale,hitMouth)){singular=true;break;}events+=2;
  }
`;
 // Keep the compact marker kernel in the much larger thin-limit program;
 // the combined specialization caused reproducible SwiftShader draw failure.
 const thinPrefix=prefix.replace(fs.readFileSync(path.join(__dirname,'markers.glsl'),'utf8'),fs.readFileSync(path.join(__dirname,'markers-general.glsl'),'utf8'));
 const thin=prune(thinPrefix+main.slice(0,begin).replace('  if(chart==3)p=v*rimScale(q);','')+loop+main.slice(end));
 return {finite,thin};
};
