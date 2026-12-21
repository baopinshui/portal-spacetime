# Physical support and clocks.
# Parallel transported material rulers. Store unit 4-frames in each chart,
# and one scalar per body segment for its size and own clock.
edit(13153,'f={...f,pair:', 'const b=m.weylScale??1;f={...f,half:mul(f.half,1/b),unit:(f.unit??1)/b,pair:')
edit(13153,'localEvent(X,m)','mul(localEvent(X,m),1/b)')
edit(13154,'f={...f,pair:', 'const b=m.weylScale??1;f={...f,half:mul(f.half,b),unit:(f.unit??1)*b,pair:')
edit(13154,'worldEvent(root.PortalGluing.four','worldEvent(mul(root.PortalGluing.four')
edit(13154,'m._gluing),m),X=>','m._gluing),b),m),X=>')
edit(13155,'mul(f.U,tau)','mul(f.U,tau*(f.unit??1))')
edit(13159,'m),dir)','m),dir*(f.unit??1))')
edit(13160,'sig*g.a','sig*m._a')
edit(13162,'g.R*g.R+tol*g.R','m._R*m._R+tol*m._R')
edit(13166,'dir*f.U[3]','dir*f.U[3]*(f.unit??1)')
edit(13174,'dot(eventPlane.n,f.U)','dot(eventPlane.n,f.U)*(f.unit??1)')
after(13227,'  if(m.weylScale!==undefined||m.pulse)g={...g,R:g.R*PortalScale.peak(m),a:g.a*PortalScale.peak(m)};')
edit(13264,'c:c-dot','c:c*(to.unit??1)/(f.unit??1)-dot')
edit(13277,'sig*O[3]-g.a','sig*O[3]-m._a')
edit(13280,'>=g.R-tol','>=m._R-tol')
edit(13341,'_a:Number(geometry.a)','_a:geometry.a*PortalScale.peak(m),_R:geometry.R*PortalScale.peak(m)')
edit(13354,'-g.R,0','-m._R,0')
edit(13354,'<g.a-EPS','<m._a-EPS')
edit(13365,'origin-range[0]','origin-range[0]*(f.unit??1)')
edit(13366,'origin+range[1]','origin+range[1]*(f.unit??1)')
edit(13379,'?range[0]', '?range[0]*(f.unit??1)')
edit(13380,'?range[1]', '?range[1]*(f.unit??1)')
edit(13390,'event:Y,proper,local:','event:Y,proper:segment.clock+elapsed/(segment.unit??1),local:')
edit(14607,'(g.R+g.a)/','(g.R+g.a)*PortalScale.peak(tr.m)/')
edit(14612,'P.bounds(tr,g.R+g.a),rr=(g.R+g.a)/','P.bounds(tr,(g.R+g.a)*PortalScale.peak(tr.m)),rr=(g.R+g.a)*PortalScale.peak(tr.m)/')
edit(14617,'m=tailMouth(tr,T)','m={...tailMouth(tr,T),weylScale:PortalScale.peak(tr.m)}')
edit(14743,'...o,...s,clock:', '...o,...s,...(s.unit!==undefined?{size:s.half}:{}),clock:')
edit(14780,'1e18,0,0','1e18,1/(s.unit??1),0')
edit(14895,'(s.clock+dt)/c','(s.clock+dt/(s.unit??1))/c')
edit(14722,'S=params.R,e=params.R+params.a,','')
after(14723,'    const b=m.weylScale??1,S=params.R*b,e=(params.R+params.a)*b;')
after(14806," if(geometry.scales[m].e)return [{...marker,attachedMouth:m,attachedPosition:offset}];")
after(14861," if(!tr.active)return [[0,0,0,0],[0,0,0,0]];")
edit(14863,'half=s.size.map(x=>x*1.8)','half=s.size.map((x,j)=>x*1.8+(1.8*x+Math.abs(offset[j]))*geometry.scales[s.attachedMouth].e)')
after(14864,'''  const bins=(geometry.scaled||info.segmented)&&tr.loop&&!tr.spinAxis?Math.min(96,Math.floor(tr.samples.length/3)):0;
  const index=offset[0]>0?0:offset[0]<0?1:2;
  if(bins){
   tr.markerSlabs??=new Float32Array(24*bins);
   for(let j=0;j<bins;j++){
    const k=8*(j*3+index);
    tr.markerSlabs.set([1e30,1e30,1e30,bins,-1e30,-1e30,-1e30,0],k);
   }
  }
  const L=[],H=[],t0=tr.samples[0].z[0];''')
edit(14865,'for(const p of tr.samples)for','for(const p of tr.samples){for')
edit(14865,'c-extent','L[j]=c-extent')
edit(14865,'c+extent','H[j]=c+extent')
after(14865,'''   if(bins){
    const a=Math.floor((L[0]-t0)*bins/tr.cycleDelta[0]),b=Math.floor((H[0]-t0)*bins/tr.cycleDelta[0]);
    for(let u=a;u<=Math.min(b,a+bins-1);u++){
     const k=8*(3*((u%bins+bins)%bins)+index),buf=tr.markerSlabs;
     for(let j=0;j<3;j++){
      buf[k+j]=Math.min(buf[k+j],L[j+1]+v[j+1]*t0);
      buf[k+4+j]=Math.max(buf[k+4+j],H[j+1]+v[j+1]*t0);
     }
    }
   }
  }''')
before(14877,'''   if(tr.markerSlabs)for(let j=0;j<tr.markerSlabs.length;j+=8)data.set(tr.markerSlabs.subarray(j,j+8),80*(row+j/8)+52);''')
# The minimum support along the current GJK normal already certifies
# separation. Waiting for simplex convergence can lose that certificate.
edit(13216,'if(gap<=tolerance*Math.sqrt(closest.d))return lower<=tolerance;', 'if(lower>tolerance)return false;\n    if(gap<=tolerance*Math.sqrt(closest.d))return true;')
edit(13217,'return lower<=tolerance;', 'return true;')
