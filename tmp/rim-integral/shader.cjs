const fs=require('fs'),path=require('path');
const chapter=require('../rim-stress-31/shader.cjs');
module.exports=(html,dir)=>{
  const original=chapter(html,dir),medium=fs.readFileSync(path.join(dir,'medium.glsl'),'utf8');
  return original.replace(/(<script id="(fragmentShader|atlasFragmentShader)"[^>]*>)([\s\S]*?)(<\/script>)/g,
    (_,head,id,source,tail)=>{
      const begin='void pgStaticTransit(', step='pgStaticStep(Q,P,h,next,momentum);Q=next;',
            end='if(!finite3(col))col=vec3(1.,0.,1.);';
      if(![begin,step,end].every(k=>source.includes(k)))throw Error('Unexpected tracer '+id);
      source=source.replace(begin,medium+'\n'+begin)
        .replace(step,`pgStaticStep(Q,P,h,next,momentum);
          if(stressMix.x>0.){
            float halfLength=.5*h*uParams.z*length(v);
            sampleStress(mix(Q,next,.25),halfLength);
            sampleStress(mix(Q,next,.75),halfLength);
          }
          Q=next;`)
        .replace(end,`if(volumeT<1.){
            float opacity=1.-volumeT;
            vec3 hue=clamp(volumeLight/opacity,0.,1.);
            col=volumeT*col-opacity*log(1.-.97*pow(hue,vec3(2.2)))/uExposure;
          }
          `+end);
      const outside='if(tp>=ts||tp>FAR*.5){';
      source=source.replace(outside,'sheetSegment(q-center(0),v,min(tp,ts));'+outside);
      if(id==='fragmentShader'){
        const fast='q=end;lengthRay+=straight;';
        const face='float bodyHit=ts;';
        if(!source.includes(fast)||!source.includes(face))throw Error('Missing face intersections');
        source=source.replace(fast,'if(rayPair==0)sheetSegment(q,v,straight);'+fast)
          .replace(face,face+'if(rayPair==0)sheetSegment(q,v,min(dt,bodyHit));');
      }else{
        source=source.replace('float bodyHit=ts;','float bodyHit=ts;if(rayPair==0)sheetSegment(q,v,min(dt,bodyHit));');
      }
      return head+source+tail;
    });
};

