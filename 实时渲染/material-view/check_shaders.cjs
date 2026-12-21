const fs=require('fs'),path=require('path'),cp=require('child_process');
const html=fs.readFileSync(path.join(__dirname,'../portal_realtime_v3_3.html'),'utf8'),dir=path.join(__dirname,'validation/compile');fs.mkdirSync(dir,{recursive:true});
const checked=[];
for(const m of html.matchAll(/<script id="([^"]+)" type="x-shader\/x-(vertex|fragment)">([\s\S]*?)<\/script>/g)){
 const stage=m[2]==='vertex'?'vert':'frag',p=path.join(dir,m[1]+'.'+stage);fs.writeFileSync(p,m[3].trim());
 const r=cp.spawnSync('C:/VulkanSDK/1.4.304.1/Bin/glslangValidator.exe',['-S',stage,p],{encoding:'utf8'});
 if(r.status!==0)throw Error(m[1]+'\n'+r.stdout+'\n'+r.stderr);checked.push(m[1]);
}
if(!checked.includes('solidFragmentShader')||!checked.includes('mapFiniteVertexShader'))throw Error('Shader inventory incomplete');
fs.writeFileSync(path.join(__dirname,'validation/shader-compile.json'),JSON.stringify({checked,allPassed:true},null,2));console.log(checked);
