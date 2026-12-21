const fs=require('fs'),path=require('path'),P=require('../chapter-seven-gravity-compare/rapier.cjs.js');
const w=__dirname;
const base=JSON.parse(fs.readFileSync(path.resolve(w,'../../剪辑/分镜/无限下落/第七节_无限下落_上下门初态.scene.json'),'utf8'));
const v=(x,y,z)=>({x,y,z});
const array=a=>[a.x,a.y,a.z];
const xyzq=q=>[q.x,q.y,q.z,q.w];

async function main(){
  await P.init();
  const seed=JSON.parse(fs.readFileSync(path.join(w,'release.json'),'utf8'));
  const world=new P.World(v(0,-1,0));
  world.timestep=1/400;
  world.numSolverIterations=10;
  const floor=base.objects.find(o=>o.id==='ground').position[1];
  world.createCollider(P.ColliderDesc.cuboid(100,1,100).setTranslation(0,floor-1,0).setFriction(.7));
  const actors={};
  for(const o of base.objects){
    if(o.id==='ground')continue;
    const desc=o.fixed?P.RigidBodyDesc.fixed():P.RigidBodyDesc.dynamic();
    desc.setTranslation(...o.position).setAngularDamping(.20/Math.sqrt(9.8));
    if(o.id==='axisx')desc.setRotation({x:0,y:Math.sin(Math.PI/4),z:0,w:Math.cos(Math.PI/4)});
    if(o.id==='loopClock')desc.setLinvel(0,0,.8);
    const b=world.createRigidBody(desc),s=o.size;
    const shape=o.type==='sphere'?P.ColliderDesc.ball(s[0]):P.ColliderDesc.cuboid(...s);
    world.createCollider(shape.setDensity(o.type==='arrow'?.09:1).setRestitution(o.type==='sphere'?.23:.08).setFriction(.70),b);
    actors[o.id]=b;
  }
  for(let j=0;j<2;j++){
    const m=base.mouths[2+j];
    const b=world.createRigidBody(P.RigidBodyDesc.dynamic().setTranslation(...m.center)
      .setLinvel(seed[j*3]||0,0,seed[6+j]||0)
      .setAngvel(v(seed[j*3+1]??(.62-.12*j),0,seed[j*3+2]||0))
      .setAngularDamping(.17/Math.sqrt(9.8)));
    for(let i=0;i<48;i++){
      const a=i*Math.PI/24;
      world.createCollider(P.ColliderDesc.ball(.32).setTranslation(2*Math.cos(a),2*Math.sin(a),0)
        .setDensity(6).setFriction(.85).setRestitution(.04),b);
    }
    // A body in the exterior chart must clear the mouth's finite excised volume.
    // The light contact hull reserves that volume without dominating rim inertia.
    const quarter=Math.SQRT1_2;
    world.createCollider(P.ColliderDesc.roundCylinder(.002,2,.337)
      .setRotation({x:quarter,y:0,z:0,w:quarter}).setDensity(.001).setFriction(.72),b);
    actors['ring'+j]=b;
  }
  const frames=[];
  for(let i=0;i<1601;i++){
    const state={};
    for(const [id,b] of Object.entries(actors))
      state[id]=[array(b.translation()),xyzq(b.rotation()),array(b.linvel())];
    frames.push(state);
    for(let n=0;n<5;n++){
      for(const b of Object.values(actors)){
        if(!b.isDynamic()||b.isSleeping())continue;
        const pos=b.translation(),vel=b.linvel(),N=1+(pos.y+3.18)/25;
        // Free geodesic in lower-mouth proper time, with contact impulses from Rapier.
        const factor=2*vel.y/(25*N);
        b.resetForces(false);
        b.addForce(v(b.mass()*factor*vel.x,b.mass()*(1-N+factor*vel.y),b.mass()*factor*vel.z),false);
      }
      world.step();
    }
    for(const id of ['ring0','ring1']){
      if(actors[id].translation().y<floor+2.32)actors[id].setAngularDamping(1.0);
    }
  }
  fs.writeFileSync(path.join(w,'falls.json'),JSON.stringify(frames));
  world.free();
}
main().catch(e=>{console.error(e);process.exitCode=1});
