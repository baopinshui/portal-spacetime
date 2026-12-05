// Pack a subset of recorded vertices with the production frame/window code.
// Return the independent double-precision scene events alongside the uploads.
const fs=require('fs'),path=require('path'),vm=require('vm');
const {c}=require('../tests/proper-runtime.cjs')();
const {scene,meta,vertices,observerFrame}=JSON.parse(fs.readFileSync(0,'utf8'));
const mouths=scene.mouths.map(m=>({...m,unitC:meta.c}));
c.geometry=new c.PortalGeometry({...scene.params,mouths});
c.camera={coordinateTime:(meta.start+observerFrame*meta.dt)*meta.c};
c.d={meta,arrays:{qstrain:new Float32Array(vertices.flat(2))}};
const window=[],width=16;
c.gl={getParameter:()=>width,activeTexture(){},bindTexture(){},createTexture(){return {};},texStorage2D(){},texParameteri(){},
 texSubImage2D(_,level,x,y,w,h,format,type,data){window[y]=Array.from(data);}};
c.solidTexture=data=>data;c.uniform=()=>{};
for(const file of ['../proper-portal/gluing.js','scene.js','frames.js']){
 vm.runInContext(fs.readFileSync(path.join(__dirname,file),'utf8'),c);
}
const table=vm.runInContext('materialFrames(d)',c);
vm.runInContext('materialVertexWindow(d)',c);
const expected=[0,1].map(chart=>vertices.map((frame,f)=>frame.map(q=>{
 const time=meta.start+meta.dt*f;
 const event=c.elasticWorld(q.slice(0,3),time,chart,meta);
 return [...event.slice(0,3),(event[3]-time)/meta.dt];
})));
const active=c.ProperPortal.setup(c.geometry).tracks[1].active;
process.stdout.write(JSON.stringify({table:Array.from(table),window:window.flat(),starts:c.d.worldVertices.starts,width,expected,active}));
