const fs=require('fs'),path=require('path'),R=require('../chapter-seven-gravity-compare/rapier.cjs.js');
const input=JSON.parse(fs.readFileSync(path.join(__dirname,'scene.json'),'utf8'));
const {hz,start,centers,half,poses,title,focal}=input;
const unit=100, s=1/unit, xyz=(x,y,z)=>({x:x*s,y:y*s,z:z*s});
const pt=p=>xyz(...p), quat=p=>({x:p[3],y:p[4],z:p[5],w:p[6]});
const run=async()=>{
 await R.init();
 const G=0;
 const world=new R.World(xyz(0,G,0));
 world.timestep=1/hz;
 world.numSolverIterations=9;
 world.numInternalPgsIterations=2;
 const frames=new Float32Array(poses.length*400*7);
 let count=0;
 const txt=world.createRigidBody(R.RigidBodyDesc.kinematicPositionBased().setTranslation(...poses[0].slice(0,3).map(x=>x*s)).setRotation(quat(poses[0])));
 const sym=new Set();
 for(const vertices of title){
    const solid=R.ColliderDesc.convexHull(Float32Array.from(vertices,v=>v*s));
    if(!solid)throw Error('degenerate title prism');
    const c=world.createCollider(solid.setRestitution(.44).setFriction(.35),txt);
    sym.add(c.handle);
 }
 const map=new Map();
 const bricks=centers.map((p,i)=>{
    const block=world.createRigidBody(R.RigidBodyDesc.dynamic().setTranslation(...p.map(x=>x*s))
        .setCanSleep(false).setCcdEnabled(true).setAngularDamping(0));
    const c=world.createCollider(R.ColliderDesc.cuboid(...half[i].map(x=>x*s)).setFriction(.52).setRestitution(.29).setDensity(1),block);
    map.set(c.handle,i);
    return {block,c};
 });
 let seen=new Set(),hits=new Set(),contacts=new Set(),direct=new Set(),maxDepth=0,peak=0,last=0;
 const first=Array(400).fill(null);
 // A single pulse from behind the wall, triggered only by a resolved type/brick contact.
 // Use tiny variations in centre of pressure to make torque part of the same impulse.
 let fired=null;
 const centre=[0,0,-460];
 const speed=1730;
 let seed=7193;
 function jitter(){
    seed=(Math.imul(1664525,seed)+1013904223)>>>0;
    return seed/2147483648-1;
 }
 function pulse(){
    for(const {block} of bricks){
       const p=block.translation();
       const ray=[p.x*unit-centre[0],p.y*unit-centre[1],p.z*unit-centre[2]];
       const r=Math.hypot(...ray);
       const impulse=speed*(1+.14*jitter())*block.mass()/r;
       const point=xyz(p.x*unit+3.1*jitter(),p.y*unit+1.9*jitter(),p.z*unit+2.1*jitter());
       block.applyImpulseAtPoint(pt(ray.map(e=>e*impulse)),point,true);
    }
 }
 for(let i=0;i<poses.length;i++){
   const f=start+i*60/hz;
   if(i>0){
      txt.setNextKinematicTranslation(pt(poses[i]));
      txt.setNextKinematicRotation(quat(poses[i]));
      world.step();
   }
   let visible=0,staticCount=0;
   for(let j=0;j<400;j++){
      const {block,c}=bricks[j],p=block.translation(),q=block.rotation();
      const x=p.x*unit,y=p.y*unit,z=p.z*unit;
      const v=block.linvel();
      peak=Math.max(peak,unit*Math.hypot(v.x,v.y,v.z));
      frames[count++]=x;frames[count++]=y;frames[count++]=z;
      frames[count++]=q.x;frames[count++]=q.y;frames[count++]=q.z;frames[count++]=q.w;
      const radius=64;
      if(z<focal+radius && Math.abs(x)<(1-z/focal)*960+radius*1.25 && Math.abs(y)<(1-z/focal)*540+radius*1.25){
        visible++;
        if(Math.abs(x-centers[j][0])<.1&&Math.abs(z-centers[j][2])<.1)staticCount++;
      }
      world.contactPairsWith(c,other=>{
        const j2=map.get(other.handle);
        if(j2!==undefined&&j2<j)return;
        world.contactPair(c,other,m=>{
          for(let t=0;t<m.numContacts();t++){
            if(m.contactImpulse(t)<=1e-6)continue;
            maxDepth=Math.max(maxDepth,-m.contactDist(t)*unit);
            if(first[j]===null)first[j]=f;
            seen.add(j);
            if(sym.has(other.handle)){direct.add(j);hits.add(j+'-'+other.handle)}
            else if(j2!==undefined){seen.add(j2);contacts.add(j*400+j2);if(first[j2]===null)first[j2]=f;}
          }
        });
      });
   }
   // With no initial motion or forces, the first nonzero velocity records the
   // CCD hit even when its manifold has not reached the iterative solver yet.
   if(fired===null && peak>1e-5){
      fired=f;
      pulse();
      console.log('single impulse on first contact at',f,'strength',speed);
   }
   if(visible>0)last=f;
   if(i%(hz/12)===0 && f<72)console.log(f,'visible',visible,'unmoved in xz',staticCount,'direct',direct.size,'all',seen.size,'brick pairs',contacts.size);
 }
 if(fired===null || direct.size===0)throw Error('impact trigger');
 const meta={direct:direct.size,total:seen.size,pairs:contacts.size,maxDepth,peak,last,first,initialSpeeds:0,gravity:G,hz,fired,centre,speed};
 console.log('max overlap',maxDepth,'maximum speed',peak,'last visible',last);
 fs.writeFileSync(path.join(__dirname,'track.bin'),Buffer.from(frames.buffer));
 fs.writeFileSync(path.join(__dirname,'impact.json'),JSON.stringify(meta));
 world.free();
};
run().catch(e=>{console.error(e);process.exitCode=1});
