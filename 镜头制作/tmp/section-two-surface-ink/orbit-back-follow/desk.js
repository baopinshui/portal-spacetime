window.installDiameterDesk=function(data,mode){
  window.diameterTime=0;window.variantMode=mode;window.sheetOpacity=mode===1?[.27,1]:mode===2?[.22,.40]:[1,1];
  let {a,h,R}=data;
  const turn=p=>[p[0],p[1],-p[2],p[3],p[4],-p[5],...p.slice(6)];

  const vec=(p,q)=>p.map((x,i)=>x-q[i]),unit=v=>{const m=Math.hypot(...v);return v.map(x=>x/m)},cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  window.setRayGeometry=function(data){
  a=data.a;h=data.h;doc.params={a,h,R};
  const rays=data.rays.map(ray=>ray.map(turn)),receiver=turn(data.receiver);
  const vertices=[];
  function emit(p,delta,color,dist,accent=0){
    const norm=p.slice(3,6);if(norm.reduce((sum,v,k)=>sum+v*(window.eyeOnPaper[k]-p[k]),0)<0)for(let i=0;i<3;i++)norm[i]*=-1;vertices.push(...p.slice(0,3).map((x,k)=>(x+delta[k]+norm[k]*.0001)/a+(k===2?.045:0)),...color,dist,accent);
  }
  function ribbon(line,width,color,accent=false){
    const make=(idx,sign)=>{const p=line[idx],q=line[Math.min(idx+1,line.length-1)],r=line[Math.max(0,idx-1)];
      const facing=accent && window.eyeOnPaper?vec(window.eyeOnPaper,p.slice(0,3)):p.slice(3,6);
      const side=unit(cross(vec(q.slice(0,3),r.slice(0,3)),facing));
      emit(p,side.map(v=>v*width*sign/2),color,p[6],accent?(window.orbitAccent||0):0);};
    for(let j=1;j<line.length;j++)for(const [k,s] of [[j-1,-1],[j-1,1],[j,1],[j-1,-1],[j,1],[j,-1]])make(k,s);
  }
  window.rayAudit={drawn:0,hidden:0};
  const quiet=window.quiet||0;
  for(const [i,line] of rays.entries()){
    const ink=[.94-.19*quiet,.50+.08*quiet,.065+.21*quiet];
    // Keep discontinuous visible runs separate. At zero thickness the depth
    // buffer cannot distinguish the two sheets at the same world position.
    let run=[];
    function paint(){
      if(run.length<2){run=[];return;}
      if(h===0 && run.some(p=>p[8]!==window.activeSide))throw Error('Back sheet in front pass');
      ribbon(run,.014*(1-.77*quiet),ink);
      for(const dist of [1.05+(i%3)*.17,2.55+(i%3)*.16,4.6]){
        const j=run.findIndex(p=>p[6]>=dist);
        if(j<=0 || j===run.length-1)continue;
        const p=run[j],dir=unit(vec(run[j-1].slice(0,3),run[j+1].slice(0,3))),axis=unit(cross(dir,p.slice(3,6)));
        for(const [u,v] of [[.083,0],[-.056,.040],[-.056,-.040]])emit(p,axis.map((z,k)=>z*v+dir[k]*u),ink,-99);
      }
      window.rayAudit.drawn+=run.length;
      run=[];
    }
    for(const p of line){
      const visible=h===0?p[8]===window.activeSide:p[7]!==0||(window.eyeOnPaper[2]-p[2])*p[5]>=0;
      if(visible)run.push(p);
      else{paint();window.rayAudit.hidden++;}
    }
    paint();
  }
  if(window.pointOpacity>0){
    const p=window.point;
    for(const [x,y] of [[-1,-1],[1,-1],[1,1],[-1,-1],[1,1],[-1,1]])
      vertices.push(p[0]/a,p[1]/a,p[2]/a+.045,x,y,2.35*window.pointOpacity,-180,0);
  }
  const f=data.front?unit([data.front[0],data.front[1],-data.front[2]]):[0,-1,0];
  const [px,py,pz,nx,ny,nz]=receiver;
 const nxy=Math.hypot(nx,ny), dx=px-Math.max(-R,Math.min(R,px)), dist=Math.hypot(dx,py);
 const rx=nxy>1e-6?-nx/nxy:dist>1e-9?dx/dist:0,ry=nxy>1e-6?-ny/nxy:dist>1e-9?py/dist:1;
 const alpha=Math.atan2(nz,nxy),ft=-ry*f[0]+rx*f[1],fm=(rx*f[0]+ry*f[1])*Math.sin(alpha)+f[2]*Math.cos(alpha);
 const fl=Math.hypot(ft,fm);
 window.receiverStamp={pose:[px,py,h*alpha+(nxy<1e-6?Math.sign(nz)*(dist-a):0),0],radial:[rx,ry,0,Math.sign(nz)],ft:fl?ft/fl:0,fm:fl?fm/fl:1,on:data.showMarker===false?0:1,shape:[R,a,h,a]};
 const triangle=[[0,0],[-.21,.18],[.21,.18]];
  const inside=[[0,.040],[-.143,.155],[.143,.155]];
  function mark(q,fill){
    vertices.push(receiver[0]/a,receiver[1]/a,receiver[2]/a+.045,...f,(fill?-120:-110)+q[0],q[1]);
  }
  for(let j=0;j<3;j++){
    const k=(j+1)%3;
    for(const q of [triangle[j],triangle[k],inside[k],triangle[j],inside[k],inside[j]])mark(q,false);
  }
  for(const q of inside)mark(q,true);
  window.diameterVertices=new Float32Array(vertices);
  };
  const doc=portalEmbedding.document();doc.params={R,a,h};portalEmbedding.load(doc);
  window.showPaper=true;window.paperState={fold:1,cut:1,arc:1,sweep:1,ink:0,guide:0,lift:.20,softPaper:1,downward:true};
  const target=[0,(15+Math.PI*.4/2)/2+2.0,.15], dir=unit([.86,.36,1.78]),range=23.5;
  window.filmCamera={target,eye:target.map((v,i)=>v+dir[i]*range),fov:33};

  const ease=v=>{const x=Math.max(0,Math.min(1,v));return x*x*x*(10+x*(-15+6*x));};
  window.paintDiameter=t=>{
    window.diameterTime=t;
    if(mode===3){
      const u=ease((t-2.55)/4.82);
      const lift=ease((t-2.46)/3.60);
      const raised=23.5*lift;window.paperState.lift=.20+raised;
      const paperZ=-.35+.68*(target[2]+.35+.5*raised);
      const elevation=(62-97*u)*Math.PI/180;
      const bearing=(21+5*u)*Math.PI/180;
      const distance=16.4-5.6*u;
      const center=[1,15+.03*u,paperZ];
      const eye=[center[0]-distance*Math.cos(elevation)*Math.cos(bearing),
                 center[1]-distance*Math.cos(elevation)*Math.sin(bearing),
                 paperZ+distance*Math.sin(elevation)];
      const aim=[center[0],center[1],paperZ-.30*u];
      window.filmCamera={target:aim,eye,fov:35+6.5*u};
      const fwd=unit(vec(aim,eye));
      const near=.018,matTop=-h/a-.032+.026*((R/a+5)/3.6);
      const bottomNear=eye[2]+near*fwd[2]-near*Math.tan(filmCamera.fov*Math.PI/360)*Math.hypot(fwd[0],fwd[1]);
      const stats=window.liftStats||(window.liftStats={minClear:Infinity,minEye:Infinity,maxLook:-90});
      stats.minClear=Math.min(stats.minClear,bottomNear-matTop);
      stats.minEye=Math.min(stats.minEye,eye[2]-matTop);
      stats.maxLook=Math.max(stats.maxLook,Math.asin(fwd[2])*180/Math.PI);
      if(bottomNear<matTop+.5)throw Error('desk clearance '+(bottomNear-matTop));

    }
    if(window.followCamera)window.filmCamera=window.followCamera;
    return PortalPaperRender.frame(960,1080,{params:doc.params,local:0,shot:{duration:54}});
  };
};

