  function ball(center,r,col,mat){
    const at=(i,j)=>{
      const t=i*tau/24,z=(j/14-.5)*Math.PI,n=[Math.cos(z)*Math.cos(t),Math.cos(z)*Math.sin(t),Math.sin(z)];
      return [add(center,mul(n,r)),n];
    };
    for(let j=0;j<14;j++)for(let i=0;i<24;i++){
      let a=at(i,j),b=at(i+1,j),c=at(i+1,j+1),d=at(i,j+1);
      for(const [p,n] of [a,b,c,a,c,d])vertex(p,n,plain,col,mat);
    }
  }
  function paperSurface(o){
    const {W,H}=window.Octant;
    const {R,s,pole,f,u}=o;
    const col=[.91,.885,.80],X=o.xdir,nx=152,ny=90;
    const sin=Math.sin,cos=Math.cos;
    const a=[],b=[];
    for(let i=0;i<=nx;i++){
      const x=2*i/nx-1,avg=W/(2*R);
      // Keep a nearly isometric printable patch around the centre.
      const lon=s*x*((1-s)*avg+s*(.81*avg+(Math.PI-.81*avg)*x**4));
      a.push([sin(lon),cos(lon)]);
    }
    for(let j=0;j<=ny;j++){
      const y=2*j/ny-1,alt=s*y*(H/(2*R)*(1-s)+s*Math.PI/2);
      b.push([sin(alt),cos(alt)]);
    }
    let lower;
    const stock=(pt)=>vertex(pt[0],pt[1],pt[2],col,14);
    function rim(v,w){
      const pa=add(v[0],mul(v[1],-.024)),pb=add(w[0],mul(w[1],-.024));
      quad(v[0],pa,pb,w[0],col,15);
    }
    for(let j=0;j<=ny;j++){
      let row=[];
      for(let i=0;i<=nx;i++){
        const x=a[i][0]*b[j][1],y=b[j][0],z=a[i][1]*b[j][1];
        const n=add(add(mul(X,x),mul(u,y)),mul(f,z));
        const pos=add(pole,mul(sub(n,f),R/s));
        row.push([pos,n,[i/nx,j/ny]]);
        if(i&&j){
          const l=lower[i-1],r=lower[i],t=row[i],h=row[i-1];
          stock(l);stock(r);stock(t);stock(l);stock(t);stock(h);
        }
        if(s<.9999){
           if(i&&j===0)rim(row[i-1],row[i]);
           if(i&&j===ny)rim(row[i],row[i-1]);
           if(j&&i===0)rim(row[i],lower[i]);
           if(j&&i===nx)rim(lower[i],row[i]);
        }
      }
      lower=row;
    }
  }
  function illustrate(o){
    const {P,p,v,w,R,L,s,O}=o;
    const blue=[.015,.43,.65],warm=[.84,.43,.07],graphite=[.16,.21,.235];
    function vector(base,vec,t,col,mat){
       if(t<=0)return;
       const tip=add(base,mul(vec,L*t)),r=Math.min(1,t*3.5);
       const shoulder=add(tip,mul(vec,-.197*r));
       tube(base,shoulder,.029*r,.029*r,col,mat,28,true);
       tube(shoulder,tip,.080*r,0,col,mat,32,true);
    }
    if(o.vis>0 && o.ink>0){
      for(const [i,corner] of [o.A,o.B,o.C].entries()){
        const radius=.046*window.Octant.ramp(o.ink,i/3,i/3+.16);
        if(radius>0)ball(add(O,mul(corner,R)),radius,graphite,16);
      }
    }
    if(o.vis>0&&o.echo>0)vector(add(O,mul(o.A,R)),o.V0,1,warm,17);
    if(o.vis>0&&o.arrow>0){
      vector(P,v,o.arrow*o.gain,blue,18);
      ball(P,.057*o.arrow,[.08,.23,.28],16);
    }
    window.gridStart=data.length/12;
    if(o.vis>0&&o.plane>0){
      const h=R*.70*o.plane;
      const point=(x,y)=>vertex(add(P,add(mul(v,x*h),mul(w,y*h))),p,[x*o.plane,y*o.plane],[1,1,1],19);
      point(-1,-1);point(1,-1);point(1,1);
      point(-1,-1);point(1,1);point(-1,1);
    }
  }
