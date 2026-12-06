const fs=require('fs'),vm=require('vm'),path=require('path');
module.exports=function(){
  const root=path.resolve(__dirname,'..'),c=vm.createContext({console,Blob,TextEncoder});
  const html=fs.readFileSync(path.join(root,'proper-portal/original-v3-before-proper.html'),'utf8');
  for(const m of [...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).slice(0,-1))vm.runInContext(m[2],c);
  for(const name of ['core','geometry','thin','thin-critical','thin-rim'])vm.runInContext(fs.readFileSync(path.join(root,'proper-portal/'+name+'.js'),'utf8'),c);
  return {c,P:c.ProperPortal};
};
