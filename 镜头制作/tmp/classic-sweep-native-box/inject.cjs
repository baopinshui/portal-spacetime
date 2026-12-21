const fs=require('fs'),path=require('path');
module.exports=function inject(html){
 const library=fs.readFileSync(path.join(__dirname,'classic.glsl'),'utf8');
 const intercept=`if(uCSOn!=0){
  vec3 cr=csLocal(q-uCSOrigin),cd=csLocal(v);
  CSH ch=csScene(cr,cd,min(ts,tp));
  if(ch.id!=0){
   vec3 at=cr+cd*ch.t;
   if(ch.id==20||ch.id==21){
    csTrailMask=0;csThrough(ch.id,at,cd);q=uCSOrigin+csWorld(at+cd*.0004);v=csWorld(cd);
    rayTime+=rayDT*ch.t;lengthRay+=ch.t;events++;continue;
   }
   vec4 paint=csShade(ch,cd,lengthRay+ch.t);
   if(paint.a>=.999){outColor=vec4(csLight+csTrans*paint.rgb,1.);return;}
   if(ch.id>=16&&ch.id<=18)csTrailMask|=1<<(ch.id-16);
   csLight+=csTrans*paint.a*paint.rgb;csTrans*=1.-paint.a;
   q+=v*(ch.t+.00045);rayTime+=rayDT*ch.t;lengthRay+=ch.t;events++;continue;
  }
 }`;
 let count=0;
 html=html.replace(/(<script[^>]*type="x-shader\/x-fragment"[^>]*>)([\s\S]*?)(<\/script>)/g,(original,a,body,z)=>{
  const cut='if(tp>=ts||tp>FAR*.5){';
  if(!body.includes(cut))return original;
  count++;
  return a+body.replace(/void main\(\)\s*\{/,()=> library+'\nvoid main(){')
   .replace(cut,()=> intercept+'\n'+cut)
   .replace('outColor=vec4(uDebug==0&&done&&!singular&&!unresolvedMouth&&!failed?displayCurve(displayRGB):displayRGB,1.);',
    'outColor=vec4(csLight+csTrans*(uDebug==0&&done&&!singular&&!unresolvedMouth&&!failed?displayCurve(displayRGB):displayRGB),1.);')+z;
 });
 if(count!==5)throw Error('unexpected classic integration count '+count);
 const marker="uniform('uCamChart','uniform1i',camera.state.chart);";
 return html.replace(marker,()=> `const filmSetup=window.sweepSetup;uniform('uCSOn','uniform1i',filmSetup?1:0);
 if(filmSetup){for(const [key,kind,val] of filmSetup)uniform(key,kind,val);}`+marker);
};
