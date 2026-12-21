const fs=require('fs'),path=require('path');
const dir=__dirname,root=path.dirname(dir),read=n=>fs.readFileSync(path.join(dir,n),'utf8');
// The legacy dynamics demo inherits its original scene shading and CSS from this fixed v3 snapshot.
const original=read('../proper-portal/original-v3-before-proper.html').replace(/\r\n/g,'\n');
const between=(start,end)=>original.slice(original.indexOf(start),original.indexOf(end,original.indexOf(start)));
const lighting=between('vec3 shadeLit(', '  float fog=uFogDistance')+'  return col;\n}\n';
const inherited='vec3 unit(vec3 x){return normalize(x);}\nconst float uSceneScale=2.;\n'+lighting+between('vec3 shade(','void sphereObject(')+between('vec3 boxChecker(','void boxObject(')+between('int digitMask(','// Past-directed photon');
let page=read('page.html').replace('/* ORIGINAL_STYLE */',between('<style>','</style>').slice(7));
const shader='#version 300 es\n'+read('geometry.glsl')+'\n'+inherited+'\n'+read('scene.glsl')+'\n'+read('../studio/display-curve.glsl')+'\n'+read('render.glsl');
for(const [key,value] of Object.entries({FRAGMENT_SHADER:shader,MODEL_JS:read('model.js'),BODY_JS:read('body.js'),APP_JS:read('app.js')}))page=page.replace('/* '+key+' */',()=>value);
const output=path.join(root,'portal_realtime_dynamic_legacy.html');fs.writeFileSync(output,page);console.log('Built '+output+' ('+Buffer.byteLength(page)+' bytes)');
