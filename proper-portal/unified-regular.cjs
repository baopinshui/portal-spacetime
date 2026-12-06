// Regular finite geometry has a > h > 0: b(s) and R+b(s)cos(beta)
// never vanish. The singular atlas and thin critical solver have separate
// bounded kernels to avoid native compiler/JIT failure, not c/motion variants.
module.exports=source=>{
 const fs=require('fs'),path=require('path'),read=name=>fs.readFileSync(path.join(__dirname,name),'utf8').replace(/\r\n/g,'\n');
 source=source.replace('struct PG{',read('control-cache.glsl')+'\nstruct PG{');
 // A hit from a previous chart is no longer a material candidate. Clear the
 // payload before transport so its vectors need not remain live across RK.
 source=source.replace('    totalSteps=iter+1;',`    totalSteps=iter+1;
    nearestRow=-1;nearestAttached=false;nearestReading=0.;nearestAttachedGlyph=0.;
    nearestPosition=nearestNormal=nearestDirection=vec3(0.);nearestAttachedU=vec4(0.);
    pmHitMouth=-1;pmHitEvent=pmHitK=vec4(0.);
    pmHitFrame=PM(vec4(0.),mat4(1.),vec3(0.),vec3(0.));
    shadeK=vec4(0.);shadeDistance=shadeLength=0.;
 `);
 source=source.replace('shadeK=frame;','');
 source=source.replace('if(chart==0)pgHasEnergy=false;','').replace('float pgConservedEnergy=0.;bool pgHasEnergy=false;','');
 const sceneQuery='float ts=chart>=3?FAR:scene4';
 if(!source.includes(sceneQuery))throw Error('Regular material-query anchor');
 source=source.replace(sceneQuery,'if(chart==0||(chart!=3&&uProperPairs[rayPair]==0))shadeK=frame;'+sceneQuery);
 source=source.replace(/PC pgControlB\(int pair,float t\)\{[^}]+\}/,'PC pgControlB(int pair,float t){return pgCachedControls(2*pair+1,t);}')
 .replace(/PC pgControlA\(int pair,float t\)\{[^}]+\}/,'PC pgControlA(int pair,float t){return pgCachedControls(2*pair,t);}');
 source=source.replace('void pgHRK(',read('inertial-rim.glsl')+'\n'+read('unit-flow.glsl')+'\n'+read('motion-transit.glsl')+'\nvoid pgHRK(');
 source=source.replace('      PG M=pgMetric','      vec4 kc,K;\n'+read('inertial-step.glsl')+'\n      PG M=pgMetric');
 source=source.replace('vec4 k0=vec4(rayDT,v),kc=pgCoord(M,k0),z=vec4(rayTime,q);','vec4 k0=vec4(rayDT,v),z=vec4(rayTime,q);kc=pgCoord(M,k0);');
 source=source.replace('Z=z;vec4 K=kc;','Z=z;K=kc;');
 // Every regular positive thickness uses continuous canonical transport.
 // Remove the old RK4/projection/rejection body, not merely its call site:
 // h/R is not a geometric branch and must not select a different solver.
 const oldStart=source.indexOf('      float quality=sqrt(uStep/.1);dt=');
 const oldEnd=source.indexOf('      shadeK=(Z-vec4(rayTime,q))/max(dt,1.e-12);',oldStart);
 if(oldStart<0||oldEnd<0)throw Error('Regular transport boundary');
 source=source.slice(0,oldStart)+`
        bool segmentOnly=uCurveQuery!=0||(chart!=3&&uObjectHeads[chart+2*rayPair]<uObjectCount);
        pgMotionTransit(rayPair,chart,z,k0,M,kc,rayScale,uBudget-iter,segmentOnly,Z,frame,K,dt,pgStepCount);
        float err=uRayMix==0.?abs(pmDot(frame,frame))/dot(frame,frame):abs(pmDot(frame,frame)-pmDot(k0,k0))/max(dot(k0,k0),1.e-10);maxError=max(maxError,err);
        if(!finite1(frame.x)||!finite3(frame.yzw)||!finite1(err)||err>.025){failed=true;break;}
      }
 `+source.slice(oldEnd);
 source=source.replace('float dt=FAR;vec4 Z=', 'int pgStepCount=1;float dt=FAR;vec4 Z=');
 source=source.replace('lengthRay+=dt;rimLength+=dt;rimSteps++;','lengthRay+=dt;rimLength+=dt;rimSteps+=pgStepCount;iter+=pgStepCount-1;totalSteps=iter+1;\n      if(frequencyLimitColor(-rayDT*rayScale)>=0.){sourceEnergy=-rayDT*rayScale;nearestRow=-1;done=true;break;}');
 const start=source.indexOf('    }else if(chart>=4&&chart<8){',source.indexOf('void main(){'));
 const end=source.indexOf('    }else{\n      vec3 sc=rimScale(q);',start);
 if(start<0||end<0)throw Error('Regular atlas boundary');
 source=source.slice(0,start)+source.slice(end);
 for(const line of ['      if(toCone(chart,q,v)){p=vec3(0.);continue;}\n','      if(toDev(chart,q,v,axisK,axisPhi,axisSign)){p=vec3(0.);continue;}\n','      if(toAxis(chart,q)){p=vec3(0.);continue;}\n'])source=source.replace(line,'');
 source=source.replace('if(uParams.y==0.&&uParams.z==0.){if(!ptCross(q,v,rayTime,rayDT,rayScale,hitMouth)){singular=true;break;}events+=2;continue;}','');
 // The regular rim uses the same Hamiltonian for a=w=0 and moving mouths.
 // Retain the exact straight-face path, but avoid duplicating a second RK
 // integrator and its boundary logic in the native compiler's main loop.
 source=source.replace('if(chart!=0&&uProperPairs[rayPair]!=0){','if(chart!=0&&(chart==3||uProperPairs[rayPair]!=0)){');
 source=source.replace('}else if(uProperPairs[rayPair]!=0){','}else if(chart==3||uProperPairs[rayPair]!=0){');
 const rim=source.indexOf('    }else{\n      vec3 sc=rimScale(q);',source.indexOf('void main(){'));
 const finish=source.indexOf('\n  }\n  if(done&&nearestRow>=0)',rim);
 if(rim<0||finish<0)throw Error('Shared regular rim boundary');
 source=source.slice(0,rim)+'    }'+source.slice(finish);
 return require('./prune-shader.cjs')(source);
};
