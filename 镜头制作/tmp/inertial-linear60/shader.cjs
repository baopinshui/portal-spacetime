const fs=require('fs'),path=require('path');
module.exports=(html,dir)=>{
const marker='if(tp>=ts||tp>FAR*.5){';
html=html.replace(/(<script id="fragmentShader"[^>]*>)([\s\S]*?)(<\/script>)/,(_,head,src,tail)=>{
 if(!src.includes(marker))throw Error('finite shader changed');
 src=src.replace('void main(){',fs.readFileSync(path.join(dir,'scene.glsl'),'utf8')+'\nvoid main(){');
 src=src.replace('float tp=FAR;int hitMouth=0;', 'if(chapterOn&&q.x>500.){ts=FAR;nearestRow=-1;}float tp=FAR;int hitMouth=0;');
 src=src.replace(marker,`if(chapterOn){
   if(q.x>500.&&tp>FAR*.5){
    vec3 plate=textureLod(chapterSky,skyCoord(normalize(v)),0.).rgb;
    if(events==0&&uCamU.x<1.000001){outColor=vec4(plate,1.);return;}
    sourceEnergy=max(1.e-8,-rayDT*rayScale);col=-log(max(vec3(.001),1.-pow(plate,vec3(2.2))))/uExposure;nearestRow=-1;done=true;break;
   }
   if(chapterTitleVisible && q.x<500.){vec3 ink;float t=titleIntercept(q,v,ink);if(t<min(ts,tp)){col=ink;sourceEnergy=max(1.e-8,-rayDT*rayScale);nearestRow=-1;done=true;break;}}
  }`+marker);
 return head+src+tail;});
return html.replace("uniform('uTanHalfFov','uniform1f'", "if(window.chapterBind)window.chapterBind(passProgram);uniform('uTanHalfFov','uniform1f'")
.replace('const VERSION=', 'window.chapterAssets='+JSON.stringify(['data:image/jpeg;base64,'+fs.readFileSync('tmp/cone-readability/delivery/f1111.jpg').toString('base64'),'data:image/png;base64,'+fs.readFileSync(path.join(dir,'glyph.png')).toString('base64')])+';const VERSION=');
};
