const fs=require('fs');
module.exports=html=>{
  const medium=fs.readFileSync('tmp/rim-stress-volume/medium.glsl','utf8');
  const marker="uniform('uTanHalfFov','uniform1f'";
  return html.replace(/(<script id="fragmentShader"[^>]*>)([\s\S]*?)(<\/script>)/,(_,head,src,tail)=>{
    const step='pgStaticStep(Q,P,h,next,momentum);Q=next;';
    const shade='if(!finite3(col))col=vec3(1.,0.,1.);';
    if(!src.includes(step)||!src.includes(shade))throw Error('shader mismatch');
    return head+src.replace('void pgStaticTransit(',medium+'\nvoid pgStaticTransit(')
      .replace(step,`pgStaticStep(Q,P,h,next,momentum);
        if(stressMix.x>0.){
          float ds=.5*h*uParams.z*length(v);
          sampleStress(mix(Q.xy,next.xy,.25),ds);sampleStress(mix(Q.xy,next.xy,.75),ds);
        }
        Q=next;`)
      .replace(shade,`bool cubePixel=false;
        if(done&&nearestRow>=0)cubePixel=int(obj(nearestRow,6).w+.5)==2;
        if(!cubePixel)col*=pow(.11,stressMix.x);
        if(volumeT<1.){
          float opacity=1.-volumeT;vec3 hue=clamp(volumeLight/opacity,0.,1.);
          col=volumeT*col-opacity*log(1.-.97*pow(hue,vec3(2.2)))/uExposure;
        }
        `+shade)+tail;
  }).replace(marker,"uniform('stressMix','uniform2fv',[window.energyInk||0,0]);"+marker);
};
