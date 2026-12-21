const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
const context=vm.createContext({});for(const name of ['core','diagram'])vm.runInContext(fs.readFileSync(path.join(__dirname,'../studio',name+'.js'),'utf8'),context);
const D=context.PortalDiagram,C=context.PortalStudioCore,near=(a,b)=>assert(Math.abs(a-b)<1e-8,`${a} != ${b}`);
for(const params of [{R:2,a:.3,h:.12},{R:2,a:.16,h:1.2},{R:.5,a:.06,h:2.4}]){
 const mesh=D.surfaces(params);assert.equal(mesh.full.length,2*mesh.left.length);
 for(const poly of mesh.full)for(let i=0;i<4;i++)D.surfacePoint(poly.patch,poly.uv[i],params).forEach((v,k)=>near(v,poly[i][k]));
 for(const u of [0,.125,.25,.375,.5,.625,.75,.875,1]){
  D.surfacePoint('throat',[u,0],params).forEach((v,k)=>near(v,D.surfacePoint('a',[u,0],params)[k]));
  D.surfacePoint('throat',[u,1],params).forEach((v,k)=>near(v,D.surfacePoint('b',[u,0],params)[k]));
 }
 const actual={left:[0,0,params.h]},spec={keys:[{t:0,expand:0},{t:1,expand:1}]};
 near(D.state(spec,1,actual,params).unfold,0);
 for(const t of [0,.1,.5,1])near(D.state({...spec,fullSurface:true},t,actual,params).unfold,D.state(spec,t,actual,params).expand);
 near(D.state({...spec,keys:[{t:0,expand:1,unfold:.3}]},0,actual,params).unfold,.3);
 const L=D.layout(params,1);for(const p of mesh.left.flat()){const a=L.warp(p),b=L.warp(Object.assign([-p[0],p[1],p[2]],{opposite:true}));near(a[0],-b[0]);near(a[1],b[1]);}
 const line={space:'surface',coordinates:'uv',patch:'throat',points:[[.375,0],[.375,1]]};C.validateAnnotation(line);
 const pts=D.annotationPoints(line,params);assert(pts.length>90);for(const p of pts)near((p[0]-params.R-params.a)**2+p[2]**2,params.h**2);
 assert.throws(()=>C.validateAnnotation({...line,patch:'bad'}));assert.throws(()=>C.validateAnnotation({...line,points:[[0,0],[0,2]]}));
 C.validateAnnotation({space:'surface',points:[[0,0,0],[1,1,1]]});C.validateAnnotation({space:'screen',points:[[0,0],[1,1]]});
}
console.log('PASS: complete mesh/UV identity, both sheet seams, optional/reversible unfold, true curved paths and schema compatibility');
const moving={freezeBackground:false,dimBackground:false,keys:[{t:0,expand:0,rect:[.046,.055,.18,.3]},{t:2,expand:1,rect:[0,0,1/3,1]}]};
const params={R:2,a:.3,h:.12},actual={left:[1,0,.12]},middle=D.state(moving,1,actual,params);
near(middle.rect[0],.023);near(middle.rect[2],(.18+1/3)/2);near(middle.dim,0);near(C.mainTime(1,moving),1);near(C.mainTime(1,{...moving,freezeBackground:true}),0);
assert(middle.animatedRect&&!middle.freezeBackground);near(D.state({...moving,keys:[{t:0,dim:0},{t:2,dim:.6}]},1,actual,params).dim,.3);
console.log('PASS: smooth rectangle, independently disabled dimming and background freeze, animated dim');
