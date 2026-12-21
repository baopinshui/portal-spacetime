// Offline host evaluation only: no browser or network access.
const fs=require('fs'),path=require('path'),Module=require('module');
let source=fs.readFileSync(path.join(__dirname,'capture_render.cjs'),'utf8');
const replace=(a,b)=>{if(!source.includes(a))throw Error('Missing capture anchor '+a);source=source.replace(a,b);};
replace("'../examples/elastic-results'","'../examples/extended-results'");
const begin=source.indexOf('const prefix='),end=source.indexOf('const color=',begin);
source=source.slice(0,begin)+`const name=process.argv[2],cut=process.argv.includes('--cut'),scenePath=process.argv.find(x=>x.startsWith('--scene=')).slice(8),scene=JSON.parse(fs.readFileSync(scenePath,'utf8')),C=scene.settings.lightSpeed,T=scene.camera.coordinateTime/C;D.setScene(scene);
`+source.slice(end);
replace("if(cut){await c.hostEval('elasticBuildCut()');",`if(cut){await c.hostEval('elasticBuildCut()');`);
// Shift both the static-mouth geometry and every outgoing world-tube bound.
replace('let unit=0,texture=0',`const exitShift=scene.mouths[0].center[0]-meta.geometry.exitX;
if(exitShift){
 meta.geometry.exitX+=exitShift;
 for(let i=0;i<meta.blocks*meta.nodes*12;i+=12){arrays.bounds[i]+=exitShift;arrays.bounds[i+4]+=exitShift;}
 for(let i=0;i<meta.fineBlocks*meta.patches*8;i+=8){arrays.fineBounds[i]+=exitShift;arrays.fineBounds[i+4]+=exitShift;}
}
// The hard modal asset contains an exact precomputed Y=0 sheet, no fictitious volume.
if(meta.centerSlice){
 c.hostEval('elasticBuildCut='+c.hostEval('elasticBuildCut.toString()').replace('links[4*idx(x,y)]=glmap[i];links[4*idx(x,y)+1]=glmap[i+(n+1)**axis];','links[4*idx(x,y)]=links[4*idx(x,y)+1]=glmap[x+(n+1)*y];'));
}
let unit=0,texture=0`);
replace("c.testGL=fake;", "fs.writeFileSync(path.join(out,'solid.frag'),c.hostEval(\"variantSource('solid')\"));c.testGL=fake;");
replace("asset:name+'.psolid.gz',resolution", "asset:name+'.psolid.gz',assetRoot:folder,geometry:meta.geometry,incomingIsometry:scene.offlineIncomingIsometry||null,resolution");
// Native loader reuses the source file's immutable large fields, while all
// changed bounds/triangles and the constructed slice are packed separately.
const mod=new Module(__filename,module);mod.filename=__filename;mod.paths=module.paths;mod._compile(source,__filename);
