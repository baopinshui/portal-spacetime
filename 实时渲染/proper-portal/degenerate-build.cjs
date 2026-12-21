const fs=require('fs'),path=require('path');
module.exports=h=>{
 const rep=(a,b)=>{if(!h.includes(a))throw Error('Degenerate geometry anchor: '+a);h=h.replace(a,b);};
 rep("if(Number(values.a)===0||Number(values.h)===0){next.a=0;next.h=0;}else if(params.a===0&&params.h===0){if(next.a>0&&next.h===0)next.h=.4*next.a;if(next.h>0&&next.a===0)next.a=2.5*next.h;}if(next.a===0&&camera.state.chart!==0)","ProperPortal.normalizeShape(next,mouthConfigs);if(next.h===0&&camera.state.chart!==0)");
 rep('a、h 可同时为零。','a、h 均可独立为零。');
 rep('纯惯性场景允许自由调整 a、h。也支持 a=h=0，并验证门体分离。','纯惯性场景允许独立调整 a、h，包括分别归零。h=0、a&gt;0 时直接粘合两张圆角门面，位置与四动量解析变换；a=0、h&gt;0 时保留长 πh 的平直通道，门沿子午截面为球面。h&lt;R 时用球面笛卡尔坐标消去极点坐标奇异项，所有方向统一保留方位耦合；存在 A=0 轴时使用相应局部展开。也支持 a=h=0，并验证门体分离。');
 rep('g.R>0&&((g.a>0&&g.h>0)||(g.a===0&&g.h===0))','g.R>0&&g.a>=0&&g.h>=0');
 rep('if(p.a>0&&p.h>0&&movingMouths(mouths))p.h=2*p.a/Math.PI;','if(movingMouths(mouths))p.h=2*p.a/Math.PI;');
 rep('if(root.ProperPortal?.movingMouths(mouths)&&a>0&&h>0)h=2*a/Math.PI;','if(root.ProperPortal?.movingMouths(mouths))h=2*a/Math.PI;');
 rep('thin=g.a===0&&g.h===0,active=moving||thin','thin=g.h===0,active=moving||thin||g.a===0');
 rep('if(p.thin&&!p.tracks[i].active){','if(this.a===0&&!p.tracks[i].active){');
 rep('function crossThin(g,hit,k,aux){',`function crossThin(g,hit,k,aux){
 if(g.a>0){const entered=g._enter4(hit,k,aux);return {...g._exit4(entered.state,entered.time,entered.k,entered.vectors,hit.i%2===0?1:-1),reflected:false};}
`);
 // At a=0 the simple zeros of b=-h cos(s/h) lie on the mouth seams.
 // Their developed coordinates remain regular (cone rate exactly one).
 // The previous radius included distance to the seam and vanished identically.
 rep('const radius=.12*Math.min(this.h*k,this.R/Math.max(k,1e-12),root,this.L-root);','const radius=.12*Math.min(this.h*k,this.R/Math.max(k,1e-12),root,this.a===0?this.h:this.L-root);');
 rep('const D=(-2*c.k*sh*sh+rs*(this.a/this.h)*sd)/ab;','const D=this.a===0?-Math.tan(r/(2*this.h))/this.h:(-2*c.k*sh*sh+rs*(this.a/this.h)*sd)/ab;');
 rep('if(nw>0&&nw>old){const t=Math.max(0,-old/(nw-old));','if(nw>0&&nw>old&&(this.a!==0||sg*Q[1]>0)){const t=Math.max(0,-old/(nw-old));');
 h=h.replaceAll('m.D=(-2.*uCone.y*sh*sh+m.rs*(uParams.y/uParams.z)*sd)/ab;','m.D=uParams.y==0.?-tan(m.r/(2.*uParams.z))/uParams.z:(-2.*uCone.y*sh*sh+m.rs*(uParams.y/uParams.z)*sd)/ab;');
 const collapsed=fs.readFileSync(path.join(__dirname,'collapsed-throat.glsl'),'utf8');
 h=h.replace(/(<script id="thinFragmentShader"[^>]*>)([\s\S]*?)(<\/script>)/,(_,a,s,b)=>{
  s=s.replace('float pmHit(vec3 x,','int collapsedContact=-1;\nfloat pmHit(vec3 x,');
  s=s.replace('if(pmHitMouth==m)pmHitMouth=-1;','if(m==collapsedContact)return FAR;if(pmHitMouth==m)pmHitMouth=-1;');
  s=s.replace('bool ptCross(',collapsed+'\nbool ptCross(');
  s=s.replace(' PM frame;vec4 worldEvent=', ' if(uParams.y>0.)return pcCross(x,v,time,kt,scale,m);\n PM frame;vec4 worldEvent=');
  return a+s+b;
 });
 h=h.replace(/(<script id="singularFragmentShader"[^>]*>)([\s\S]*?)(<\/script>)/,(_,a,s,b)=>{
  // A straight exterior segment cannot cross the same inertial plane twice.
  // Track its last seam instead of inventing a positive exterior thickness.
  s=s.replace('void externalToThroat4(', 'int zeroExteriorContact=-1;\nvoid externalToThroat4(');
  s=s.replace('  rayPair=m/2;', '  zeroExteriorContact=-1;rayPair=m/2;');
  s=s.replace('  m+=2*rayPair;float kap=', '  m+=2*rayPair;if(uParams.y==0.)zeroExteriorContact=m;float kap=');
  s=s.replace('  vec4 event=mouthLocalEvent(m,vec4(rayTime,worldP));','  if(m==zeroExteriorContact)return FAR;\n  vec4 event=mouthLocalEvent(m,vec4(rayTime,worldP));');
  s=s.replace('  float speed=length(v);if(!(speed>1.e-16)',`  if(uParams.y==0.){
    if(v.z==0.)return FAR;
    float t=-p.z/v.z;vec2 hit=p.xy+t*v.xy;
    return t>epsGeo()&&t<=cutoff&&dot(hit,hit)<=uParams.x*uParams.x?t:FAR;
  }
  float speed=length(v);if(!(speed>1.e-16)`);
  s=s.replace('if(nw>0.&&nw>old){','if(nw>0.&&nw>old&&(uParams.y!=0.||sg*Q.y>0.)){');
  s=s.replace('Cone coneMetric(',fs.readFileSync(path.join(__dirname,'zero-exterior.glsl'),'utf8')+'\nCone coneMetric(');
  s=s.replace('      vec3 sc=rimScale(q);float b0=',`      if(uParams.y==0.&&uParams.z<uParams.x){
        float dt,side;if(!pzAdvance(q,v,dt,side)){singular=true;break;}
        lengthRay+=dt;rimLength+=dt;rayTime+=rayDT*dt;rimSteps++;
        if(side!=0.){rimToFace(chart,q,v,side);events++;}continue;
      }
      vec3 sc=rimScale(q);float b0=`);
  return a+s+b;
 });
 // A zero-radius exterior disk has two distinct sides; position.z alone
 // cannot select one. Select the entering face from the local ray tangent.
 if(!h.includes('float sig=x.z>=0.?1.:-1.;'))throw Error('Missing entering side');
 h=h.replaceAll('float sig=x.z>=0.?1.:-1.;','float sig=uParams.y==0.?-sign(v.z):(x.z>=0.?1.:-1.);');
 return h;
};
