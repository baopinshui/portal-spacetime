const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');const root=path.join(__dirname,'..'),context=vm.createContext({});
for(const f of ['studio/core.js','studio/diagram.js','embedding/model.js','embedding/render.js'])vm.runInContext(fs.readFileSync(path.join(root,f),'utf8'),context);
const C=context.PortalStudioCore,D=context.PortalDiagram,M=context.PortalEmbeddingModel,R=context.PortalEmbeddingRender,near=(a,b,eps=1e-7)=>assert(Math.abs(a-b)<eps,`${a} != ${b}`);
const lesson=M.validate(JSON.parse(fs.readFileSync(path.join(root,'examples/embedding-lesson.json'),'utf8'))),test=M.validate(JSON.parse(fs.readFileSync(path.join(root,'examples/embedding-construction-test.json'),'utf8'))),source=JSON.parse(fs.readFileSync(path.join(root,'embedding/manuscript.json'),'utf8'));
assert.equal(lesson.shots.length,16);assert.equal(test.duration,40);assert.equal(lesson.fps,60);
const included=Array.from(lesson.shots.flatMap(s=>Array.from(s.sourceParagraphs||[])));assert.deepStrictEqual(included,source.paragraphs.map(p=>p.paragraph));assert(!included.includes(55));
for(const shot of lesson.shots)for(const n of shot.narration||[])assert.equal(n.text,source.paragraphs.find(p=>p.paragraph===n.paragraph).text);
for(const t of [0,7,11,15,19,23,31,38]){const frame=M.sample(test,t),polys=R.construction(frame);assert(polys.flat().every(p=>p.every(Number.isFinite)));}
near(M.sample(test,0).paint,0);near(M.sample(test,0).cut,0);near(M.sample(test,7).cut,1);near(M.sample(test,11).join,1);near(M.sample(test,11).connectSweep,0);near(M.sample(test,19).connectSweep,1);near(M.sample(test,38).paint,1);
// Check exact intrinsic length preservation while bending paper.
for(const fold of [0,.2,.7,1])for(const s of [-.6,0,.6]){const e=1e-5,p=M.paperPoint(.2,s-e,fold,.55,.9),q=M.paperPoint(.2,s+e,fold,.55,.9);near(C.norm(C.sub(q,p))/(2*e),1,1e-7);}
// 4D revolution preserves the meridian metric and adds rho² dphi².
const p=[1.3,.2,.4],e=1e-5;for(const phi of [0,.7,2,6]){const a=M.lift(p,phi-e),b=M.lift(p,phi+e);near(C.norm(C.sub(b,a))/(2*e),p[0],1e-7);near(C.norm(M.lift(p,phi)),C.norm(p));}
near(M.sweepU(0,test.params),.375);near(M.sweepU(1,test.params),1.375);
for(let i=1;i<=200;i++)assert(M.sweepU(i/200,test.params)>M.sweepU((i-1)/200,test.params));
// For constant-speed meridians and cylindrical diagonals, the acceleration
// has no tangential component: these are geodesics, not arbitrary UV curves.
for(const g of test.shots[0].geodesicLines.filter(g=>g.type!=='neck')){const uv=M.geodesicUV(g),first=uv[0],last=uv.at(-1);for(const t of [.15,.4,.7]){
 const point=t=>D.surfacePoint('throat',C.mix(first,last,t),test.params),pm=point(t-e),p0=point(t),pp=point(t+e),acc=p0.map((x,i)=>(pp[i]-2*x+pm[i])/(e*e)),u=C.mix(first,last,t);
 const du=C.sub(D.surfacePoint('throat',[u[0]+e,u[1]],test.params),D.surfacePoint('throat',[u[0]-e,u[1]],test.params)),dv=C.sub(D.surfacePoint('throat',[u[0],u[1]+e],test.params),D.surfacePoint('throat',[u[0],u[1]-e],test.params));
 near(C.dot(acc,C.unit(du)),0,4e-4);near(C.dot(acc,C.unit(dv)),0,4e-4);
}}
// The neck is the reflection-symmetric W=0 locus: transverse acceleration is zero.
for(const p of M.geodesicUV({type:'neck'}).map(uv=>D.surfacePoint('throat',uv,test.params)))near(p[2],0);
assert.throws(()=>M.geodesicUV({type:'cylinder',from:[.2,0],to:[.4,1]}));assert.throws(()=>M.validate({...lesson,fps:30}));
console.log('PASS: exact source coverage, staged construction, isometric paper bend, 4D lift metric, analytic geodesics and 60 fps');

vm.runInContext(fs.readFileSync(path.join(root,'embedding/paper-film.js'),'utf8'),context);
const F=context.PortalPaperFilm;
const film=M.validate(JSON.parse(fs.readFileSync(path.join(root,'examples/embedding-paper-film.json'),'utf8')));
const geom=F.geometry(film.params),track=F.cameraTrack(geom,16/9);
const {R:halfStraight,h:halfGap}=geom;
for(const g of [geom,F.geometry({R:2,a:1,h:.04}),F.geometry({R:.2,a:1,h:.65})]){
  const {rows}=g,entry=rows.find(p=>p.dist===g.parts[0].to),exit=rows.find(p=>p.dist===g.parts[3].to);
  near(exit.turn-entry.turn,1);near(entry.p[2],g.h);near(exit.p[2],-g.h);
  const center=rows.findIndex(r=>r.turn===.5);
  near(rows[center].p[2],0);
  assert(rows[center-1].p[2]>0 && rows[center+1].p[2]<0);
  const momenta=[[],[]];
  for(let j=1;j<rows.length-1;j++){
    const [a,b,c]=rows.slice(j-1,j+2);
    assert(a.turn<=b.turn+1e-9 && a.p[2]>=b.p[2]-1e-10);
    const step=C.sub(b.p,a.p),next=C.sub(c.p,b.p),v0=C.unit(step),v1=C.unit(next);
    const dv=C.sub(v1,v0),tangential=C.sub(dv,C.mul(b.n,C.dot(dv,b.n)));
    assert(2*C.norm(tangential)/(c.dist-a.dist)<.015,'excess geodesic curvature at '+j);
    const capCenter=Math.sign(b.p[0])*g.R;
    if([a,b,c].every(r=>Math.abs(r.p[0])>g.R+1e-7) && b.turn>0 && b.turn<1){
      const v=C.unit(C.add(v0,v1));
      momenta[b.turn<.5?0:1].push((b.p[0]-capCenter)*v[1]-b.p[1]*v[0]);
    }
  }
  for(const values of momenta){assert(values.length>200);near(Math.max(...values)-Math.min(...values),0,1e-4);}
}
let lastInk=0,lastDir,peakTurn=0,maximumHeadY=0;
for(let frame=0;frame<=film.duration*60;frame++){
  const t=frame/60,cam=track(t/film.duration),s=F.animation(geom,t),dir=C.unit(C.sub(cam.target,cam.eye));
  assert(s.ink>=lastInk-1e-9);lastInk=s.ink;
  if(lastDir)peakTurn=Math.max(peakTurn,Math.acos(C.clamp(C.dot(lastDir,dir),-1,1))*180/Math.PI*60);
  lastDir=dir;
  const [x,y,z]=cam.eye,rho=Math.hypot(Math.max(0,Math.abs(x)-halfStraight),y);
  if(t>=9 && Math.abs(x)<=geom.X && Math.abs(y)<=geom.Y && rho>=1)
    assert(Math.abs(Math.abs(z)-halfGap)>.02,'camera crosses a sheet at '+t);
  if(t>=12.1&&t<=24.65){assert(Math.abs(z)<halfGap&&rho>1,'camera left inter-sheet orbit');}
  if(t>=33.6&&t<=48.6)assert(rho<1-halfGap&&Math.abs(z)<halfGap,'camera left throat aperture');
  if(t>=29.1){
    const d=C.sub(geom.strokeAt(s.ink).p,cam.eye),right=C.unit([dir[1],-dir[0],0]);
    const up=[right[1]*dir[2],-right[0]*dir[2],right[0]*dir[1]-right[1]*dir[0]];
    const depth=C.dot(d,dir),tan=Math.tan(cam.fov*Math.PI/360);assert(depth>0);
    const headY=Math.abs(C.dot(d,up))/(depth*tan);maximumHeadY=Math.max(maximumHeadY,headY);
    assert(headY<.98&&Math.abs(C.dot(d,right))/(depth*tan*16/9)<.98,'ink tip outside frame at '+t);
  }
}
near(lastInk,geom.total);
// Check both one-sided velocity limits at every spline knot and at the ends of all moves.
for(let knot=1;knot<F.duration*6;knot++){
  const t=knot/6,e=1e-5;
  for(const key of ['eye','target']){
    const before=track((t-e)/F.duration)[key],at=track(t/F.duration)[key],after=track((t+e)/F.duration)[key];
    assert(C.norm(C.sub(C.sub(after,at),C.sub(at,before)))/e<.001);
  }
}
console.log('PASS: one-turn crossing geodesic, continuous camera velocity, lens clearances and ink framing',
  {peakLookDirectionDegreesPerSecond:peakTurn,maximumInkTipVerticalNDC:maximumHeadY});
