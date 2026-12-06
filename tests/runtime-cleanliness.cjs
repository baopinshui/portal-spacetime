// Audit the shipped artifact, rather than trusting build-time source removal.
const fs=require('fs'),vm=require('vm'),assert=require('assert'),crypto=require('crypto');
const file='portal_realtime_v3_3.html',html=fs.readFileSync(file,'utf8');
const obsolete=['pgHRK','pgConstrain','pgHasEnergy','pgConservedEnergy','pgFlowGeometry','ensureUnitsInertial','variantKind','properFrameSubmitted','properPollFirstFrame','properFirstFrameFence','properFirstFrameKind','unitsFrameToken','setAnalyticPass','thinLimit','togglePause','pzMeridian'];
for(const name of obsolete)assert(!new RegExp('\\b'+name+'\\b').test(html),name);
assert(!/uParams\.z\s*[<>]=?\s*\.01\s*\*\s*uParams\.x/.test(html));
const shaders=[],scripts=[];
for(const [all,attributes,source] of html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)){
 const id=attributes.match(/id="([^"]+)"/)?.[1];
 if(/x-shader/.test(attributes)){
  const log=console.log;console.log=()=>{};let pruned;
  try{pruned=require('../proper-portal/prune-shader.cjs')(source);}finally{console.log=log;}
  assert.equal(pruned,source,'Unreachable GLSL survived: '+id);shaders.push(id);
 }else{new vm.Script(source,{filename:id||'inline-'+scripts.length});scripts.push(id||'inline-'+scripts.length);}
}
assert.deepEqual(shaders.slice().sort(),[
  'atlasExteriorShader','atlasFragmentShader','fragmentShader','mapFiniteVertexShader',
  'materialExteriorShader','resolveFragmentShader','singularFragmentShader',
  'solidFragmentShader','thinFragmentShader','vertexShader'
]);
const report={file,sha256:crypto.createHash('sha256').update(html).digest('hex'),version:html.match(/const VERSION='([^']+)'/)[1],obsoleteAbsent:obsolete,thicknessSelectedSolverAbsent:true,shaders,scriptsSyntaxChecked:scripts.length};
fs.writeFileSync('tests/artifacts/runtime-cleanliness.json',JSON.stringify(report,null,2));console.log('PASS runtime cleanliness',JSON.stringify(report));
