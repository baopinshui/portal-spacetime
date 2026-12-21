module.exports=(html,mode)=>{
 return html.replace(/(<script id="passage(?:Fast)?Shader" [^>]*>)([\s\S]*?)(<\/script>)/g,(_,first,s,last)=>{
  s=s.replace('if(uDebug==6){outColor=vec4(rayTime,q);return;}',`if(uDebug==11){outColor=vec4(float(events),float(totalSteps),float(nearestRow),sourceEnergy);return;}
  if(uDebug==6){outColor=vec4(rayTime,q);return;}`)
  .replace('if(tp>=ts||tp>FAR*.5){',`
  if(uDebug==100+iter||uDebug==200+iter||uDebug==300+iter){
    vec4 E=vec4(rayTime,q),V=vec4(rayDT,v);
    if(uDebug==100+iter)outColor=vec4(float(chart),float(hitMouth),float(cutPiece),tp);
    if(uDebug==200+iter)outColor=E;
    if(uDebug==300+iter)outColor=V*rayScale;
    return;
  }
  if(tp>=ts||tp>FAR*.5){`);
  return first+s+last
 })
}
