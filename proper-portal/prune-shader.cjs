// Remove unreachable function definitions before handing GLSL to drivers.
// All overloads of a referenced name are retained; declarations, structs,
// uniforms and global initializers are preserved verbatim.
module.exports=function prune(source){
 const types=new Set(['void','bool','int','uint','float','vec2','vec3','vec4','ivec2','ivec3','ivec4','uvec2','uvec3','uvec4','bvec2','bvec3','bvec4','mat2','mat3','mat4',...[...source.matchAll(/\bstruct\s+(\w+)/g)].map(m=>m[1])]);
 const pattern=/\b(\w+)\s+(\w+)\s*\([^;{}]*\)\s*\{/g,functions=[];let m;
 while((m=pattern.exec(source))){if(!types.has(m[1]))continue;const start=m.index,open=pattern.lastIndex-1;let end=open+1,depth=1;while(depth&&end<source.length){if(source[end]==='{')depth++;if(source[end]==='}')depth--;end++;}if(depth)throw Error('Unbalanced GLSL function '+m[2]);functions.push({name:m[2],start,end,body:source.slice(open,end)});pattern.lastIndex=end;}
 const globals=functions.reduceRight((s,f)=>s.slice(0,f.start)+s.slice(f.end),source),calls=s=>[...s.matchAll(/\b(\w+)\s*\(/g)].map(m=>m[1]),used=new Set(['main',...calls(globals)]);let changed=true;while(changed){changed=false;for(const f of functions)if(used.has(f.name))for(const name of calls(f.body))if(!used.has(name)){used.add(name);changed=true;}}
 const removed=functions.filter(f=>!used.has(f.name));console.log('Dynamic shader: removed '+removed.length+' unreachable functions');return removed.reduceRight((s,f)=>s.slice(0,f.start)+s.slice(f.end),source);
};
