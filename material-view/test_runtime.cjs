const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path'),here=__dirname;
const read=p=>fs.readFileSync(path.join(here,p),'utf8');
const base={console,Math,Float32Array,Int32Array,Map,Set,Promise,Array,JSON,Number};
const ctx=vm.createContext({...base,elasticState:{dataset:null},canvas:{width:1000,height:600},camera:{state:{chart:0,q:[0,0,0]},U:[1,0,0,0],coordinateTime:1,_restDirections:()=>[[1,0,0],[0,1,0],[0,0,1]]},settings:{fov:90,rayMode:0},params:{R:2,a:.09},geometry:{mouths:[]},ProperPortal:{setup:()=>({tracks:[]})},PortalStudioCore:{rayVisual:()=>({blend:0})},lightC:()=>299792458});
vm.runInContext(read('coverage.js'),ctx);
function cover(bounds,mouths=[]){ctx.elasticState.dataset={coverBounds:bounds,meta:{}};ctx.geometry.mouths=mouths;ctx.ProperPortal.setup=()=>({tracks:mouths.map(()=>({active:false}))});return vm.runInContext('materialCover(null)',ctx);}
assert.equal(cover([[[-1,-1,-5],[1,1,-3]]]),null);
const front=cover([[[-.1,-.1,5],[.1,.1,6]]]);assert(front&&front[2]<100&&front[3]<100);
const through=cover([[[-1,-1,-5],[1,1,-3]]],[{center:[0,0,8],velocity:[0,0,0]}]);assert(through&&through[2]>0);
ctx.elasticState.dataset=null;assert.equal(vm.runInContext('materialCover(null)',ctx),null);
ctx.camera.state.chart=3;assert.deepEqual(Array.from(cover([])),[0,0,1000,600]);ctx.camera.state.chart=0;
// A current-time BVH does not get replaced with the full 30-second sweep.
assert.equal(cover([[[-1,-1,-5],[1,1,-3]]]),null);
vm.runInContext(read('scene.js'),ctx);
const physics={metric:'portal-symmetric-new',c:299792458,params:{R:2,a:.09,h:.18/Math.PI},mouths:[{center:[0,0,0],velocity:[0,0,0],basis:[[1,0,0],[0,1,0],[0,0,1]],clock:0},{center:[6,0,0],velocity:[0,0,0],basis:[[1,0,0],[0,1,0],[0,0,1]],clock:0}]};
ctx.p=physics;vm.runInContext('elasticValidateScene({settings:{lightSpeed:p.c},params:p.params,mouths:p.mouths},{physics:p})',ctx);
assert.throws(()=>vm.runInContext('elasticValidateScene({},{})',ctx));
assert.throws(()=>vm.runInContext('elasticValidateScene({settings:{lightSpeed:1},params:p.params,mouths:p.mouths},{physics:p})',ctx));
assert.throws(()=>vm.runInContext('elasticValidateScene({settings:{lightSpeed:p.c},params:p.params,mouths:p.mouths.map((m,i)=>i?{...m,motion:{keys:[]}}:m)},{physics:p})',ctx));
// The integration kernels and step formulas are independent of intersection.
const official=read('../portal_realtime_v3_3.html'),candidate=official;
const extract=(s,id)=>s.match(new RegExp('<script id="'+id+'"[^>]*>([\\s\\S]*?)</script>'))[1];
const plain=extract(official,'fragmentShader'),material=extract(candidate,'solidFragmentShader');
function fn(s,name){const at=s.indexOf('void '+name+'('),open=s.indexOf('{',at);let end=open+1,n=1;while(n){if(s[end]==='{')n++;if(s[end]==='}')n--;end++;}assert(at>=0);return s.slice(at,end);}
for(const k of ['pgStaticRK','pgStaticStep','pgMotionRK'])assert.equal(fn(material,k),fn(plain,k));
const atlas=extract(candidate,'atlasFragmentShader');
for(const k of ['pgStaticRK','pgStaticStep','pgStaticTransit'])assert.equal(fn(atlas,k),fn(material,k));
assert(!material.includes('uCurveQuery'));assert(!/if\(segmentOnly\)\{float/.test(material));assert(material.includes('if(matCurve)return matSimplex'));
assert(!material.includes('float advance=ts+3.e-5'));assert(!material.includes('emptyFaceSegment'));assert(material.includes('materialSegment(chart,q,'));
const baseline=JSON.parse(read('validation/promotion-baseline.json'));
for(const k of ['fragmentShader','thinFragmentShader','singularFragmentShader'])assert.equal(require('crypto').createHash('sha256').update(extract(candidate,k).replace(/\r\n/g,'\n')).digest('hex'),baseline.ordinaryShaders[k]);
const report={coverageTests:6,sceneValidationTests:4,unchangedIntegrationKernels:['pgStaticRK','pgStaticStep','pgMotionRK'],atlasUsesSameStaticTransit:true,ordinaryShaderBytesIdentical:true,materialDoesNotShortenSteps:true};
fs.writeFileSync(path.join(here,'validation/runtime-tests.json'),JSON.stringify(report,null,2));console.log(report);
