// Keep the expensive scene intersection and material shading at one call site.
// D3D drivers inline GLSL functions; duplicated calls multiply compilation cost.
module.exports=source=>{
 const start=source.indexOf('void main(){');let pre=source.slice(0,start),s=source.slice(start);
 const change=(a,b)=>{if(!s.includes(a))throw Error('Dynamic main anchor: '+a.slice(0,60));s=s.replace(a,()=>b);};
 const begin=s.indexOf('      PG M=pgMetric'),end=s.indexOf('      if(chart!=3){vec3 chord=',begin),finish=s.indexOf('      q=Z.yzw;',end);
 if(begin<0||end<0||finish<0)throw Error('Dynamic integration block');
 let integration=s.slice(begin,end).replace('float quality=sqrt(uStep/.1),dt=','float quality=sqrt(uStep/.1);dt=').replace('vec4 Z=z,K=kc;','Z=z;vec4 K=kc;').replace('vec4 frame=pgFrame(end,K);','frame=pgFrame(end,K);');
 s=s.slice(0,begin)+'      if(chart!=3&&ts<=dt){done=true;break;}\n'+s.slice(finish);
 change('    if(chart==0){\n      float ts=scene4(0,q,v,rayTime,rayDT);',
  '    if(chart==0)pgHasEnergy=false;float dt=FAR;vec4 Z=vec4(rayTime,q),frame=vec4(rayDT,v);shadeK=frame;\n    if(chart!=0){\n'+integration+'      shadeK=(Z-vec4(rayTime,q))/max(dt,1.e-12);\n    }\n    float ts=chart==3?FAR:scene4(chart,q,shadeK.yzw,rayTime,shadeK.x);shadeDistance=ts;shadeLength=lengthRay;\n    if(chart==0){');
 change('  float L=HALFPI*uParams.z;', '  vec4 shadeK=vec4(0.);float shadeDistance=0.,shadeLength=0.;\n  float L=HALFPI*uParams.z;');
 change('        if(nearestRow>=0)shadeObjectHit(vec4(rayDT,v),rayScale,lengthRay,ts,col,sourceEnergy);\n        else {col=sky(v);sourceEnergy=max(1.e-8,-rayDT*rayScale);}', '        if(nearestRow<0){col=sky(v);sourceEnergy=max(1.e-8,-rayDT*rayScale);}');
 change('  if(uDebug==6){', '  if(done&&nearestRow>=0)shadeObjectHit(shadeK,rayScale,shadeLength,shadeDistance,col,sourceEnergy);\n  if(uDebug==6){');
 change('for(int m=0;m<16;m++){if(m>=uMouthCount)break;float tm=pmHit','for(int m=0;m<uMouthCount;m++){float tm=pmHit');
 return pre+s;
};
