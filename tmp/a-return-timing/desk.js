window.installDiameterDesk=function(data,mode){
  window.diameterTime=0;window.variantMode=mode;window.sheetOpacity=mode===1?[.27,1]:mode===2?[.22,.40]:[1,1];
  const {a,h,R}=data;
  const turn=p=>[p[0],p[1],-p[2],p[3],p[4],-p[5],...p.slice(6)];

  const vec=(p,q)=>p.map((x,i)=>x-q[i]),unit=v=>{const m=Math.hypot(...v);return v.map(x=>x/m)},cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  window.setRayGeometry=function(data){
  const rays=data.rays.map(ray=>ray.map(turn)),receiver=turn(data.receiver);
  const vertices=[];
  function emit(p,delta,color,dist){
    const norm=p.slice(3,6);if(norm[0]*.86+norm[1]*.36+norm[2]*1.78<0)for(let i=0;i<3;i++)norm[i]*=-1;vertices.push(...p.slice(0,3).map((x,k)=>(x+delta[k]+norm[k]*.0001)/a+(k===2?.045:0)),...color,dist,0);
  }
  function ribbon(line,width,color){
    const make=(idx,sign)=>{const p=line[idx],q=line[Math.min(idx+1,line.length-1)],r=line[Math.max(0,idx-1)];
      const side=unit(cross(vec(q.slice(0,3),r.slice(0,3)),p.slice(3,6)));
      emit(p,side.map(v=>v*width*sign/2),color,p[6]);};
    for(let j=1;j<line.length;j++)for(const [k,s] of [[j-1,-1],[j-1,1],[j,1],[j-1,-1],[j,1],[j,-1]])make(k,s);
  }
  if(!data.front)for(const line of rays)ribbon(line,.021,[.59,.265,.018]);
  for(const line of rays)ribbon(line,data.front?.017:.013,data.front?[.95,.51,.04]:[1,.69,.12]);
  for(const [i,line] of rays.entries()){
    for(const distance of [1.05+(i%3)*.17,2.55+(i%3)*.16,4.6]){
      const j=Math.round(distance/.025);if(j+1>=line.length)continue;
      const p=line[j],direct=unit(vec(line[j-1].slice(0,3),line[j+1].slice(0,3))),side=unit(cross(direct,p.slice(3,6)));
      for(const [x,y] of [[.083,0],[-.056,.040],[-.056,-.040]])emit(p,side.map((v,k)=>v*y+direct[k]*x),[.96,.52,.035],-99);
    }
  }
  const f=data.front?unit([data.front[0],data.front[1],-data.front[2]]):[0,-1,0];
  const horizontal=unit(cross(f,receiver.slice(3,6)));
  const triangle=[[0,0],[-.22,.40],[.22,.40]];
  const inside=[[0,.082],[-.151,.362],[.151,.362]];
  for(let j=0;j<3;j++){
    const k=(j+1)%3;
    for(const q of [triangle[j],triangle[k],inside[k],triangle[j],inside[k],inside[j]])
      if(data.front){
        vertices.push(receiver[0]/a,receiver[1]/a,receiver[2]/a+.045,...f,-110+q[0],q[1]);
      }else emit(receiver,horizontal.map((v,k)=>v*q[0]-f[k]*q[1]),[.047,.071,.078],-99);
  }
  window.diameterVertices=new Float32Array(vertices);
  }; window.setRayGeometry(data);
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

