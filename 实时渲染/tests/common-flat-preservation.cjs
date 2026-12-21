const fs=require('fs'),path=require('path'),assert=require('assert');
const root=path.resolve(__dirname,'..'),before=path.join(__dirname,'artifacts/common-flat-before'),old=fs.readFileSync(path.join(before,'portal_realtime_v3_3.html'),'utf8'),now=fs.readFileSync(path.join(root,'portal_realtime_v3_3.html'),'utf8');
function span(s,a,b){const i=s.indexOf(a),j=s.indexOf(b,i);assert(i>=0&&j>i,a);return s.slice(i,j);}
assert.equal(span(now,'let properProgram=null','function getState(){'),span(old,'let properProgram=null','function getState(){'),'Renderer, compilation, warmup, transfer map, stencil and frame loop changed');
assert.equal(fs.readFileSync(path.join(root,'proper-portal/geometry.js'),'utf8'),fs.readFileSync(path.join(before,'proper-portal/geometry.js'),'utf8'),'Camera/event crossing integrator changed');
function kernels(html,name){const values=[];for(const m of html.matchAll(new RegExp('\\b(?:float|int|bool|void|vec[234]|mat[234]|PM|PC)\\s+'+name+'\\s*\\(','g'))){const start=m.index,body=html.indexOf('{',start);let i=body+1,depth=1;while(depth&&i<html.length){if(html[i]==='{')depth++;if(html[i]==='}')depth--;i++;}assert(!depth);values.push(html.slice(start,i));}assert(values.length,name);return [...new Set(values)].sort();}
for(const name of ['mouthHitLocal','pmControls','pmAt','pmHit','pmLocate','scene4','pgHRK'])assert.deepEqual(kernels(now,name),kernels(old,name),name+' changed');
for(const id of ['solidFragmentShader','fragmentShader','mapFiniteVertexShader','thinFragmentShader']){assert(now.includes('id="'+id+'"'));}
console.log('PASS renderer/compilation/warmup/cache/transfer/stencil/frame loop, camera crossing and mouth intersection kernels preserved verbatim');
