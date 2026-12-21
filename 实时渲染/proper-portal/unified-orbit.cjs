// Retain the validated circular-orbit acceleration as a uniform-selected
// specialization of the general model, including its exact SI-limit formulas.
function functions(source){
 const re=/\b(void|bool|int|float|vec[234]|mat[234]|PM|PC|PG)\s+(\w+)\s*\(([^;{}]*)\)\s*\{/g,result=new Map();let m;
 while((m=re.exec(source))){let end=re.lastIndex,depth=1;while(depth&&end<source.length){if(source[end]==='{')depth++;if(source[end]==='}')depth--;end++;}result.set(m[2],{start:m.index,end,open:re.lastIndex-1,type:m[1],name:m[2],params:m[3],text:source.slice(m.index,end)});re.lastIndex=end;}
 return result;
}
module.exports=(source,specialize)=>{
 const original=functions(source),special=functions(specialize(source));let result=source;
 // The circular frame needs its cancellation-free exact formulas at large c.
 // Keep only these local fast paths. Duplicating the complete intersection,
 // marker and metric call graphs multiplies native compiler work.
 for(const old of [...original.values()].reverse()){
  if(!['pmAt','pmLocate'].includes(old.name))continue;
  const f=special.get(old.name);if(!f||old.text===f.text)continue;
  const name='general_'+f.name,args=f.params.split(',').filter(s=>s.trim()).map(s=>s.trim().split(/\s+/).at(-1)).join(',');
  const general=old.text.replace(new RegExp('\\b'+f.name+'\\s*\\('),name+'(');
  const branch=`if(!uElasticEnabled)return ${name}(${args});`;
  const at=f.open-f.start+1,body=f.text.slice(0,at)+branch+f.text.slice(at);
  const extra=f.name==='pmAt'&&!original.has('pmControls')?special.get('pmControls').text+'\n':'';
  result=result.slice(0,old.start)+extra+general+'\n'+body+result.slice(old.end);
 }
 return result.replace('#version 300 es','#version 300 es\nuniform bool uElasticEnabled;\nuniform highp vec4 uElasticOrbit;');
};
