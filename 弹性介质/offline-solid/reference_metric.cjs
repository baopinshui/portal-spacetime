const fs=require('fs'),path=require('path'),vm=require('vm');
const base=path.join(__dirname,'..'),html=fs.readFileSync(path.join(base,'proper-portal/original-v3-before-proper.html'),'utf8'),c=vm.createContext({console,Blob,TextEncoder});
for(const m of [...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).slice(0,-1))vm.runInContext(m[2],c);
for(const name of ['gluing','core','geometry'])vm.runInContext(fs.readFileSync(path.join(base,'proper-portal/'+name+'.js'),'utf8'),c);
const period=2*Math.PI/(2/Math.sqrt(3)/12),keys=[{tau:0,a:[1/18,0,0],omega:[0,1/9,0]},{tau:period,a:[1/18,0,0],omega:[0,1/9,0]}];
const g=new c.PortalGeometry({R:2,a:.3,h:.12,mouths:[{center:[-10,0,0],basis:[[1,0,0],[0,1,0],[0,0,1]],velocity:[0,0,0],clock:0,gluing:{twist:0,handedness:'preserve'}},{center:[6,0,0],basis:[[-1,0,0],[0,1,0],[0,0,-1]],velocity:[0,0,-.5],clock:0,motion:{mode:'loop',keys}}]});
c.ProperPortal.setup(g);const rows=[];
for(let i=0;i<151;i++){let q=[.6*Math.sin(i),.3*Math.cos(3*i),(-1+2*i/150)*g.L],v=[.03*Math.sin(i),.01,-.35],M=c.ProperPortal.metric(g,{chart:1,q},2),k=[1,...v],gk=M.gamma(k);rows.push({q,v,g:M.g,a:v.map((x,j)=>-gk[j+1]+x*gk[0])});}
fs.writeFileSync(path.join(__dirname,'reference_metric.json'),JSON.stringify(rows));console.log('exported original v3 metric and connection for',rows.length,'points');
