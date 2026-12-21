// Build output must contain the current renderer only, not compatibility
// stubs or state belonging to the replaced renderer/scheduler.
module.exports=h=>{
 const removeFunction=name=>{
  const start=h.indexOf('function '+name+'(');if(start<0)throw Error('Cleanup function: '+name);
  const open=h.indexOf('{',start);let end=open+1,depth=1;
  while(depth){if(h[end]==='{')depth++;if(h[end]==='}')depth--;if(++end>=h.length)throw Error('Cleanup boundary: '+name);}
  h=h.slice(0,start)+h.slice(end);
 };
 for(const name of ['ensureUnitsInertial','variantKind','properFrameSubmitted','properPollFirstFrame'])removeFunction(name);
 for(const [from,to] of [
  ['ensureProperKindRaw(variantKind(kind))','ensureProperKindRaw(kind)'],
  ['if(ensureUnitsInertial()&&(!ProperPortal.setup(geometry).active||ensureProperProgram()))return;','if(ensureProperProgram())return;'],
  [' if(!ensureUnitsInertial())return;unitsPrepareFrame();',' unitsPrepareFrame();'],
  [' if(ready&&!ensureUnitsInertial()){lastFrame=now;raf=requestAnimationFrame(tick);return;}',''],
  ['  if(!view)properFrameSubmitted();',''],
  [' if(!properPollFirstFrame())return false;',''],
  ["let properFirstFrameFence=null,properFirstFrameKind=null;",''],
  ["unitsEpoch=0,unitsFrameToken='',unitsLoading=false","unitsEpoch=0,unitsLoading=false"],
  ["unitsFrameToken='';",''],
  ['setAnalyticPass(v){/* Legacy hook: analytic shortcuts are now inside the shared tracer. */},','']
 ]){if(!h.includes(from))throw Error('Cleanup anchor: '+from);h=h.replace(from,to);}
 // Shader extensions can orphan helpers after the first reachability pass.
 h=h.replace(/(<script id="[^"]+" type="x-shader\/x-(?:vertex|fragment)">)([\s\S]*?)(<\/script>)/g,(_,a,source,b)=>a+require('./prune-shader.cjs')(source).replace('vec4 pgFlowGeometry;','').replace('float pgConservedEnergy=0.;bool pgHasEnergy=false;','').replace('if(chart==0)pgHasEnergy=false;','')+b);
 for(const name of ['ensureUnitsInertial','variantKind','properFrameSubmitted','properPollFirstFrame','properFirstFrameFence','properFirstFrameKind','unitsFrameToken','setAnalyticPass','pgHRK','pgConstrain','pgHasEnergy','pgConservedEnergy','pgFlowGeometry']){
  if(new RegExp('\\b'+name+'\\b').test(h))throw Error('Obsolete runtime survived build: '+name);
 }
 if(/uParams\.z\s*[<>]=?\s*\.01\s*\*\s*uParams\.x/.test(h))throw Error('Thickness-selected legacy solver survived build');
 h=h.replace('门框使用 Hamilton 方程的 RK4，按角速率、曲率和度规变化率选步长，过步后插值到第一个接缝。无 RK45 拒绝重试。','常规有限厚度使用 σ=s/h、ξ=λ/h 的归一化 Hamilton 方程，先解析消去厚度分母，再以固定五阶公式推进。接缝事件从连续轨迹求出，不拒步重算；惯性平直段保留解析解。退化坐标片使用对应的局部展开方程。');
 return h;
};
