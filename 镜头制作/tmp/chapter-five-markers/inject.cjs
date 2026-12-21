const fs=require('fs'),path=require('path');
module.exports=function airShot(raw,airFile=path.join(__dirname,'air.glsl')){
 const floorMarker='float ax=1.-smoothstep(.025*cell,.025*cell+fp,min(abs(pos.x),abs(pos.z)));base=mix(base,vec3(.8),ax*.75);';
 const seed=require('../classic-sweep-pillar/inject.cjs')(raw);
 const air=fs.readFileSync(airFile,'utf8');
 let count=0;
 const html=seed.replace(/(<script[^>]*type="x-shader\/x-fragment"[^>]*>)([\s\S]*?)(<\/script>)/g,(original,a,s,z)=>{
  if(!s.includes('struct CSH{'))return original;
  function change(from,to){if(!s.includes(from))throw Error('Missing aerial shader hook: '+from);s=s.replace(from,()=>to);}
  const start='float cell=max(obj(row,5).x,.01),checker=';
  const i=s.indexOf(start),j=s.indexOf(floorMarker,i);
  if(i<0||j<0)throw Error('ground material is missing');
  const floor=s.slice(i,j+floorMarker.length);
  const shared='vec3 floorMaterial(vec3 pos,float cell,float fp){vec3 base;'+floor.replace(start,'float checker=')+'return base;}';
  change(floor,'base=floorMaterial(pos,max(obj(row,5).x,.01),fp);');
  change('vec3 shadeLit(vec3 base',shared+'\n'+air+'\nvec3 shadeLit(vec3 base');
  change('return mix(col,vec3(.16,.23,.28),fog);','return airDistance(mix(col,vec3(.16,.23,.28),fog),dist);');
  const ray='vec4 past=-uCamU+n.x*uCamRight+n.y*uCamUp+n.z*uCamForward;';
  if(air.includes('float cloudEdge('))change(ray,'if(uAir.y>0.&&uAir.y<1.&&cloudEdge()<0.)n.x=-n.x;\n  '+ray);
  change('outColor=vec4(csLight+csTrans*paint.rgb,1.);','outColor=vec4(airBank(csLight+csTrans*paint.rgb),1.);');
  const final='csLight+csTrans*(uDebug==0&&done&&!singular&&!unresolvedMouth&&!failed?displayCurve(displayRGB):displayRGB)';
  change('outColor=vec4('+final+',1.);','outColor=vec4(airBank('+final+'),1.);');
  // Include the outgoing straight trajectories when the camera pulls away.
  change('vec3(5.4,2.7,4.58)','vec3(16.,2.7,18.)');
  count++;return a+s+z;
 });
 if(count!==5)throw Error('aerial shader count '+count);
 return html.replace('const VERSION=',()=> 'window.airTypeURL="data:image/png;base64,'+
  fs.readFileSync(path.join(__dirname,'ground-type.png')).toString('base64')+'";const VERSION=')
  .replace("uniform('uTanHalfFov','uniform1f'", "if(window.airBind)window.airBind(passProgram);uniform('uTanHalfFov','uniform1f'");
};
