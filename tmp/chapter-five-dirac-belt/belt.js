// A two-turn rotation contracts continuously across concentric shells.
// The inner shell rotates rigidly with the underside of the cube. The outer
// shells and the attachment on the mat remain in the laboratory frame.
const DiracBelt=(()=>{
  const add=(a,b)=>a.map((x,i)=>x+b[i]),mul=(a,m)=>a.map(x=>x*m);
  const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  const dot=(a,b)=>a.reduce((v,x,i)=>v+x*b[i],0);
  const unit=a=>mul(a,1/Math.hypot(...a));
  const rz=(p,a)=>[Math.cos(a)*p[0]-Math.sin(a)*p[1],Math.sin(a)*p[0]+Math.cos(a)*p[1],p[2]];
  const size=1.42,half=.56,cubeZ=2.70,foot=.026,width=.39,thick=.020,n=120;
  const sub=(a,b)=>a.map((x,i)=>x-b[i]);
  // Equal arclength samples of the fair ribbon, with its clamped material frames.
  const bytes=Uint8Array.from(atob('__BELT_SAMPLES__'),c=>c.charCodeAt(0));
  const samples=new Float32Array(bytes.buffer),phases=samples.length/(6*(n+1));
  function sections(spin){
    const cycle=((spin/(4*Math.PI))%1+1)%1, phase=cycle*phases,k=Math.floor(phase),u=phase-k;
    const offsets=[-1,0,1,2].map(d=>(k+d+phases)%phases*(n+1)*6);
    function interp(j){
      const [a,b,c,d]=offsets.map(offset=>samples[offset+j]);
      return b+u*.5*((c-a)+u*((2*a-5*b+4*c-d)+u*(3*(b-c)+d-a)));
    }
    const rows=[];
    for(let i=0;i<=n;i++){
      const j=i*6;
      rows.push({C:[interp(j),interp(j+1),interp(j+2)],W:unit([interp(j+3),interp(j+4),interp(j+5)]),v:9.10*i/n});
    }
    for(let i=0;i<=n;i++){
      const row=rows[i],T=i===0||i===n?[0,0,-1]:unit(sub(rows[i+1].C,rows[i-1].C));
      row.N=unit(cross(T,row.W));row.W=unit(cross(row.N,T));
    }
    return rows;
  }
  function angle(frame){
    const first=18,last=698,up=60,down=80;
    const integral=(t,length)=>{
      if(t<=0)return 0;if(t>=length)return t-length/2;
      const u=t/length;return length*u**3*(1-u/2);
    };
    const t=Math.max(0,Math.min(last-first,frame-first));
    return 4*Math.PI*(integral(t,up)-integral(t-(last-first-down),down))/(last-first-(up+down)/2);
  }
  function mesh(spin,g){
    const result=[],scale=Math.max(1,g.X/3.6),cy=g.Y+Math.PI*g.h/2;
    const orientation=Math.atan2(-1.13,.08),origin=[1.13,-.24,foot];
    const world=p=>add([0,cy,0],mul(rz(add(origin,mul(p,size)),orientation),scale));
    const vertex=(p,n,uv,col,mat)=>[...world(p),...rz(n,orientation),...uv,...col,mat];
    function quad(a,b,c,d){result.push(...a,...b,...c,...a,...c,...d);}
    const rows=sections(spin);
    const surface=(r,y,z)=>add(r.C,add(mul(r.W,y*width/2),mul(r.N,z*thick/2)));
    for(let i=0;i<n;i++){
      const a=rows[i],b=rows[i+1];
      for(const face of [-1,1]){
        const color=face===1?[.98,.66,.27]:[.97,.87,.66],mat=face===1?12:13;
        const at=(r,y)=>vertex(surface(r,y,face),mul(r.N,face),[(y+1)/2,r.v],color,mat);
        quad(at(a,-1),at(a,1),at(b,1),at(b,-1));
        const rim=(r,z)=>vertex(surface(r,face,z),mul(r.W,face),[0,r.v],[.46,.245,.12],14);
        quad(rim(a,1),rim(a,-1),rim(b,-1),rim(b,1));
      }
    }
    function box(center,extents,yaw,col,mat){
      for(let k=0;k<3;k++)for(const sign of [-1,1]){
        const u=(k+1)%3,v=(k+2)%3,normal=[0,0,0];normal[k]=sign;
        const at=(a,b)=>{
          const p=[0,0,0];p[k]=sign*extents[k];p[u]=a*extents[u];p[v]=b*extents[v];
          return vertex(add(center,rz(p,yaw)),rz(normal,yaw),[2*a,2*b],col,mat);
        };
        quad(at(-1,-1),at(1,-1),at(1,1),at(-1,1));
      }
    }
    box([0,0,cubeZ],[half,half,half],spin+.25,[.095,.86,.88],15);
    // A flush slot at the mat and a matching slot on the cube make the
    // two material attachment points visible, even when the band is edge-on.
    function slot(row,z){
      const yaw=Math.atan2(row.W[1],row.W[0]);
      box([row.C[0],row.C[1],z],[width*.65,.065,.030],yaw,[.25,.24,.21],14);
    }
    slot(rows[0],cubeZ-half-.008);slot(rows[n],.029);
    return new Float32Array(result);
  }
  return {angle,mesh,sections,width,thick,cubeZ,half,foot};
})();
