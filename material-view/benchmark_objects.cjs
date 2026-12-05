// Pack the ordinary scene rows, including both mouths' built-in markers,
// with the actual viewer functions. The benchmark sends these rows to ANGLE.
const fs=require('fs'),path=require('path'),vm=require('vm');
const {c}=require('../tests/proper-runtime.cjs')();
const html=fs.readFileSync(path.join(__dirname,'../portal_realtime_v3_3.html'),'utf8');
const scene=JSON.parse(fs.readFileSync(process.argv[3]||path.join(__dirname,'../examples/material-results/slow-rim-exterior/scene.json'),'utf8'));
c.params=scene.params;c.geometry=new c.PortalGeometry({...scene.params,mouths:scene.mouths});
c.sceneObjects=scene.objects;c.gl=null;c.time=Number(process.argv[2]);c.light=scene.settings.lightSpeed;
const math=html.indexOf('const sceneMath=');
vm.runInContext(html.slice(math,html.indexOf('\n};',math)+3),c);
for(const name of ['simpleSegment','markerSegments','properMarkerSegments','unitsSegment','buildObjectIndex','packScene']){
 const start=html.indexOf('function '+name+'('),open=html.indexOf('{',start);let end=open+1,depth=1;
 while(depth){if(html[end]==='{')depth++;if(html[end]==='}')depth--;end++;}
 vm.runInContext(html.slice(start,end),c);
}
vm.runInContext('let bodySegments=[...sceneObjects.filter(o=>o.type==="plane").map(o=>({...o,...simpleSegment(o)})),...markerSegments()].map(s=>unitsSegment(s,time*light,light)),objectTextureData,objectsDirty;packScene();globalThis.result=objectTextureData;',c);
const {width,height,index,data}=c.result;
process.stdout.write(JSON.stringify({width,height,heads:Array.from(index.heads),data:Array.from(data)}));
