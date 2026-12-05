from pathlib import Path
d=Path('tmp/spacelike-default-rendezvous');p=d/'next.js';s=p.read_text('utf-8-sig')
s=s.replace('zFinal=vc*(-.30),gap=.98','zFinal=vc*(-.50),gap=1.70').replace('accelDt=2.6,coastDt=1.0,accelT=P-.30','accelDt=1.45,coastDt=.60,accelT=P-.50').replace('[-1.17,.61,zStart]','[-.88,.60,zStart]').replace('P-.30','P-.50')
i=s.index(' function shift(');j=s.index(" let loaded=",i)
s=s[:i]+''' const forwardWide=unit(sub(wideAim,wide)),rightWide=unit(C.cross(forwardWide,up)),upWide=unit(C.cross(rightWide,forwardWide));
 const anglesOut={m0:154,m1:22,'ground-clock-left':-13,'ground-clock-right':76,'incoming-lab-clock':-160,returning:123};
 const anglesIn={m0:170,m1:25,m2:110,m3:-18,loopClock:58,clock1:143,sphere1:11,sphere2:-152,sphere3:48,box1:157,box2:84,platformB:3,axisx:-151,axisz:-23};
 const offsets=new Map();
 function shift(layout,outgoing,k,key){
   if(key==='ground')return zero;
   const id=(outgoing?'o':'i')+key,order=outgoing?oldOrder:newOrder,i=order.indexOf(key);
   if(i<0)throw Error('unstaged actor '+key);
   if(!offsets.has(id)){
    const mouth=/^m(\\d)$/.exec(key);
    const o=layout.objects.find(x=>x.id===key);
    let q=mouth?layout.mouths[+mouth[1]].center:o?o.position:at(lastPose.coordinateTime);
    if(outgoing&&key==='m1')q=add(B,mul(vel,lastPose.coordinateTime));
    const d=sub(q,wide),depth=Math.max(8,dot(d,forwardWide)),tangent=Math.tan(66*Math.PI/360);
    const a=(outgoing?anglesOut:anglesIn)[key]*Math.PI/180,dx=Math.cos(a),dy=Math.sin(a);
    const pad=(key==='platformB'?Math.hypot(...o.size):mouth?3.45:o?Math.hypot(...o.size):1.2)+1.7;
    const hx=depth*tangent+pad,hy=depth*tangent*1080/1920+pad;
    const tx=(Math.sign(dx||1)*hx-dot(d,rightWide))/dx,ty=(Math.sign(dy||1)*hy-dot(d,upWide))/dy;
    const reach=Math.max(5,Math.min(tx>0?tx:1e5,ty>0?ty:1e5));
    offsets.set(id,add(mul(rightWide,dx*reach),mul(upWide,dy*reach)));
   }
   const n=outgoing?(k-106-i*2.1)/(127-i*2.1):(k-235-i*.52)/(141+i*.5);
   const u=outgoing?limit(n):1-limit(n),f=u*u*(2.25-1.25*u);
   return add(mul(offsets.get(id),f),[0,1.15*Math.sin(Math.PI*f),0]);
 }
'''+s[j:]
i=s.index('  const eye=add(mix(wide,entry,u)');j=s.index('  const aim=',i)
s=s[:i]+'''  const p1=[-23.4,12.0,-8.6],p2=[-6.1,3.2,1.4],v0=1-u;
  const eye=wide.map((v,i)=>v0**3*v+3*v0*v0*u*p1[i]+3*v0*u*u*p2[i]+u**3*entry[i]);
'''+s[j:]
s=s.replace('mix(66,83,ramp(k,443,686))','mix(66,91,ramp(k,443,686))').replace('fov=83-9*ramp','fov=91-9*ramp')
p.write_text(s,'utf8');(d/'shot.js').write_text((d/'head.js').read_text('utf8')+s,'utf8')
