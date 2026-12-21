// One ray loop for inertial, accelerated and zero-thickness portals. Keep
// analytic inertial charts and share the scene/material call sites.
const fs=require('fs'),path=require('path');
module.exports=(source,staticTail)=>{
 const rep=(a,b)=>{if(!source.includes(a))throw Error('Unified shader anchor: '+a.slice(0,100));source=source.replace(a,()=>b);};
 rep('    }else{\n      PG M=pgMetric','    }else if(uProperPairs[rayPair]!=0){\n      PG M=pgMetric');
 rep('    }\n  }\n  if(uDebug==6)',staticTail+'\n  }\n  if(uDebug==6)');
 source=require('./optimize-main.cjs')(source);
 rep('    if(chart!=0){\n','    if(chart!=0&&uProperPairs[rayPair]!=0){\n');
 // The cone/developed charts have no scene objects. Preserve the source
 // anchor used by the elastic extension while avoiding invalid object rows.
 rep('float ts=chart==3?FAR:scene4','float ts=chart>=3?FAR:scene4');
 const face=source.indexOf('      float ts=abs(v.z)>'),cone=source.indexOf('    }else if(chart>=4',face);
 source=source.slice(0,face)+source.slice(face,cone).replace(/\bts\b/g,'faceExit')+source.slice(cone);
 rep('      float bodyHit=FAR;\n      if(!emptyFaceSegment(chart,q,q+v*dt))bodyHit=scene4(chart,q,v,rayTime,rayDT);','      float bodyHit=ts;');
 rep('        if(bodyHit<FAR*.5)shadeObjectHit(vec4(rayDT,v),rayScale,lengthRay,bodyHit,col,sourceEnergy);\n        else {col=sky(v);sourceEnergy=max(1.e-8,-rayDT*rayScale);}','        if(nearestRow<0){col=sky(v);sourceEnergy=max(1.e-8,-rayDT*rayScale);}');
 // Use the smaller general marker solver for the combined thin-limit kernel.
 rep(fs.readFileSync(path.join(__dirname,'markers.glsl'),'utf8'),fs.readFileSync(path.join(__dirname,'markers-general.glsl'),'utf8'));
 return source;
};
