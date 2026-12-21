(function(root){
'use strict';
const {add,sub,mul,unit,norm,mix,clamp,ease,dot}=root.PortalStudioCore;
const pi=Math.PI;
const smoothRange=(t,a,b)=>ease((t-a)/(b-a));
// Linear travel with short, C1 acceleration and braking ramps.
function travel(t,a,b){
  const x=clamp((t-a)/(b-a)),r=.12;
  if(x<r)return x*x/(2*r*(1-r));
  if(x>1-r)return 1-(1-x)*(1-x)/(2*r*(1-r));
  return (x-r/2)/(1-r);
}
// Half a turn from the middle of the back straight at z=0 to the upper
// sheet. Reflect it across x=0 and z=0 to obtain the other half. Latitude
// d runs from 0 (neck) to pi/2 (sheet). Each straight unfolds to a plane.
// On the round end, dl² = h² dd² + r(d)² db², r = 1-h cos(d).
// Clairaut's constant J = r cos(alpha), alpha measured from the parallel.
function crossingHalf(R,h){
  const sinc=x=>Math.abs(x)<1.e-5?1-x*x/6:Math.sin(x)/x;
  const radius=d=>1-h+2*h*Math.sin(d/2)**2;
  function trial(logStart){
    const start=Math.exp(logStart),r1=radius(start),tan1=h*start/R;
    const J=r1/Math.hypot(1,tan1);
    // tan(alpha)/d. Factoring out latitude avoids subtracting two nearly
    // identical squared radii when the orbit is close to the neck.
    function scaledTangent(d,logRatio){
      const ratio=Math.exp(-logRatio);
      const diff=.5*(-Math.expm1(-2*logRatio))*sinc((d+start)/2)*sinc((d-start)/2);
      return Math.hypot(h*ratio/R,Math.sqrt(h*(radius(d)+r1)*diff)/J);
    }
    let lo=start,hi=pi/2;
    for(let i=0;i<56;i++){
      const d=(lo+hi)/2,tan=d*scaledTangent(d,Math.log(d)-logStart);
      if(d+R*tan/h>pi/2)hi=d;else lo=d;
    }
    const end=(lo+hi)/2,maxV=Math.sqrt(Math.max(0,Math.log(end)-logStart));
    // b is the azimuth on the semicircular end. v² = log(d/d_start)
    // resolves both the nearly equatorial portion and the departure.
    function azimuthRate(v){
      const d=Math.exp(logStart+v*v);
      return 2*v*h/(radius(d)*scaledTangent(d,v*v));
    }
    function advance(v0,v1){
      const m=(v0+v1)/2,w=(v1-v0)/2;
      return w*(.3478548451374538*(azimuthRate(m-.8611363115940526*w)+azimuthRate(m+.8611363115940526*w))
        +.6521451548625461*(azimuthRate(m-.3399810435848563*w)+azimuthRate(m+.3399810435848563*w)));
    }
    let angle=0;
    for(let i=0;i<64;i++)angle+=advance(maxV*i/64,maxV*(i+1)/64);
    return {start,end,logStart,maxV,advance,angle};
  }
  // The two straight lengths are R. A vanishing starting latitude
  // gives arbitrarily many azimuthal turns, while d_start=pi/4 gives zero.
  let high=Math.log(pi/4),low=high-1;
  while(trial(low).angle<pi)low=high-2*(high-low);
  for(let i=0;i<52;i++){
    const mid=(low+high)/2;
    if(trial(mid).angle>pi)low=mid;else high=mid;
  }
  const cap=trial((low+high)/2),points=[];
  function append(s,d){points.push({s,d});}
  for(let i=0;i<=96;i++)append(R*i/96,cap.start*i/96);
  let angle=0;
  for(let i=1;i<=320;i++){
    const v=cap.maxV*i/320;
    angle+=cap.advance(cap.maxV*(i-1)/320,v);
    append(R+angle,Math.exp(cap.logStart+v*v));
  }
  const frontSeam=points.length-1;
  for(let i=1;i<=96;i++)append(R+pi+R*i/96,mix(cap.end,pi/2,i/96));
  return {points,frontSeam,exitAngle:Math.atan2(h*(pi/2-cap.end),R)};
}
function geometry(params){
  // Camera, stock dimensions and fibre scale are all in units of the hole half-width.
  const R=params.R/params.a,h=params.h/params.a,X=R+2.05,Y=2.32,perimeter=4*R+2*pi;
  // Counterclockwise as seen from +Z. The seam is the midpoint of the near straight.
  function rim(turn,radius=1){
    let s=(turn-Math.floor(turn))*perimeter;
    if(s<R)return {p:[s,-radius,0],n:[0,-1,0],t:[1,0,0]};
    s-=R;
    if(s<pi)return end(R,s-pi/2,radius);
    s-=pi;
    if(s<2*R)return {p:[R-s,radius,0],n:[0,1,0],t:[-1,0,0]};
    s-=2*R;
    if(s<pi)return end(-R,s+pi/2,radius);
    return {p:[-R+s-pi,-radius,0],n:[0,-1,0],t:[1,0,0]};
  }
  function end(x,angle,radius){
    const cos=Math.cos(angle),sin=Math.sin(angle);
    return {p:[x+radius*cos,radius*sin,0],n:[cos,sin,0],t:[-sin,cos,0]};
  }
  const half=crossingHalf(R,h),rows=[],parts=[];
  function append(p,n,turn){
    const last=rows.at(-1);
    rows.push({p,n,turn,dist:last?last.dist+norm(sub(p,last.p)):0});
  }
  function mark(kind){parts.push({kind,from:parts.at(-1)?.to??0,to:rows.at(-1).dist});}
  const along=Math.cos(half.exitAngle),across=Math.sin(half.exitAngle);
  const extension=Math.min(1.35,(Y-1.1)/across,(X-.12)/along);
  function sheet(length,side){
    append([-side*along*length,-1-across*length,side*h],[0,0,side],side===1?0:1);
  }
  function wall({s,d},side){
    const turn=.5-side*s/perimeter,c=Math.cos(d),sn=Math.sin(d);
    const {p,n}=rim(turn,1-h*c);
    append([p[0],p[1],side*h*sn],[-n[0]*c,-n[1]*c,side*sn],turn);
  }
  for(let i=0;i<=64;i++)sheet(extension*(1-i/64),1);
  mark('upper');
  const halfRows=half.points;
  for(let i=halfRows.length-2;i>=0;i--){
    wall(halfRows[i],1);
    if(i===half.frontSeam)mark('entry');
  }
  for(let i=1;i<halfRows.length;i++){
    wall(halfRows[i],-1);
    if(i===half.frontSeam)mark('lap');
  }
  mark('exit');
  for(let i=1;i<=64;i++)sheet(extension*i/64,-1);
  mark('lower');
  const total=rows.at(-1).dist;
  function strokeAt(d){
    let lo=0,hi=rows.length-1;
    while(hi-lo>1){const m=(lo+hi)>>1;if(rows[m].dist<=d)lo=m;else hi=m;}
    const A=rows[lo],B=rows[hi],u=clamp((d-A.dist)/(B.dist-A.dist));
    return {p:mix(A.p,B.p,u),n:unit(mix(A.n,B.n,u))};
  }
  return {R,h,X,Y,perimeter,rim,rows,parts,total,strokeAt};
}
const duration=54;
function animation(g,t){
  const fold=smoothRange(t,.9,6.1),cut=smoothRange(t,6.6,8.9);
  const arc=travel(t,12.1,13.8),sweep=travel(t,14.15,24.65);
  const times=[29.1,31.4,33.6,48.6,50.9,53];
  // Match velocities across the ink sections with a monotone Hermite time map.
  const d=[0,...g.parts.map(part=>part.to)],speeds=d.slice(1).map((v,i)=>(v-d[i])/(times[i+1]-times[i]));
  const slopes=d.map((_,i)=>i===0||i===d.length-1?0:2/(1/speeds[i-1]+1/speeds[i]));
  let i=0;while(i<times.length-2&&t>times[i+1])i++;
  const dt=times[i+1]-times[i],u=clamp((t-times[i])/dt),v=1-u;
  const distance=mix(d[i],d[i+1],u*u*(3-2*u))+dt*u*v*(v*slopes[i]-u*slopes[i+1]);
  return {fold,cut,arc,sweep,ink:distance,guide:1-smoothRange(t,24.65,26.9)};
}
function cameraPose(g,t,aspect){
  const {R,h,X,Y}=g,{fold,sweep,ink:distance}=animation(g,t);
  const head=g.strokeAt(distance),back=g.strokeAt(Math.max(0,distance-.85));
  const view=(eye,target,fov)=>({eye,target,fov});
  const blend=(a,b,w)=>view(mix(a.eye,b.eye,w),mix(a.target,b.target,w),mix(a.fov,b.fov,w));
  const fit=Math.max(1,1.6/aspect),flatCenter=[0,Y+pi*h/2,-h];
  const flat=view(add(flatCenter,mul([-1.13,-.08,1.30],Math.max(Y*2+pi*h/2,X)*2.25*fit)),flatCenter,42);
  const top=view(mul([-.58,-1.26,.98],Math.max(X,3.35)*1.68*fit),[0,0,0],41);
  const gate=view([1.0,-Y-1.32,.16*h],[.02,-.64,0],53);
  const lead=g.rim(sweep+.067),front=g.rim(sweep),eye=add(lead.p,mul(lead.n,.97));
  eye[2]=.19*h;
  const target=add(front.p,mul(front.n,-.32*h));target[2]=.02*h;
  const orbit=view(eye,target,58);
  let cam=blend(flat,top,smoothRange(t,1.15,6.3));
  if(t<7){
    // Frame the raised free edge as it passes through vertical. The bounding
    // profile includes the semicircular spine, not just the four paper corners.
    const bend=pi*h,angle=pi*fold,profile=[[ -Y,-h ]];
    for(let j=0;j<=16;j++){
      const s=bend*j/16,b=angle*j/16,si=b>.00001?Math.sin(b)/b:1;
      profile.push([Y+s*si,-h+s*(b>.00001?2*Math.sin(b/2)**2/b:0)]);
    }
    const tip=profile.at(-1);
    profile.push([tip[0]+2*Y*Math.cos(angle),tip[1]+2*Y*Math.sin(angle)]);
    const mid=k=>(Math.max(...profile.map(p=>p[k]))+Math.min(...profile.map(p=>p[k])))/2;
    const center=mix([0,mid(0),mid(1)],[0,0,0],smoothRange(t,5,6.6));
    const dir=unit(sub(cam.target,cam.eye)),right=unit([dir[1],-dir[0],0]);
    const up=[right[1]*dir[2],-right[0]*dir[2],right[0]*dir[1]-right[1]*dir[0]];
    const tan=Math.tan(cam.fov*pi/360);
    let dist=norm(sub(cam.eye,cam.target));
    for(const x of [-X,X])for(const [y,z] of profile){
      const p=sub([x,y,z],center),along=dot(p,dir);
      const fitX=Math.abs(dot(p,right))/(tan*aspect*.89)-along;
      const fitY=Math.abs(dot(p,up))/(tan*.86)-along;
      dist=Math.max(dist,fitX,fitY);
    }
    cam=view(sub(center,mul(dir,dist)),center,cam.fov);
  }
  cam=blend(cam,gate,smoothRange(t,9,10.96));
  cam=blend(cam,orbit,smoothRange(t,10.30,12.08));
  if(t>=24.65){
    cam=blend(cam,gate,smoothRange(t,24.65,26.52));
    cam=blend(cam,top,smoothRange(t,25.98,28.9));
  }
  // Enter the aperture from above before dropping below the upper sheet.
  const high=view(add(head.p,[-1.25,1.05,2.15]),head.p,54);
  cam=blend(cam,high,smoothRange(t,29.5,32.05));
  const insideOffset=Math.min(1.06,1.50*(1-h));
  // The trailing point supplies the tangential lead-in. Keep the lens on the
  // open side of the wall during the entire circuit, including both rounded ends.
  const inward=[back.n[0],back.n[1],0],inset=norm(inward)>.001?unit(inward):[0,1,0];
  const followEye=add(back.p,mul(inset,insideOffset));followEye[2]=.55*h;
  const entryEye=[head.p[0]-.72,head.p[1]+insideOffset,.55*h];
  const follow=view(mix(entryEye,followEye,smoothRange(t,33.6,35.2)),mix(back.p,head.p,.94),69);
  cam=blend(cam,follow,smoothRange(t,32.05,33.65));
  const below=view([followEye[0],followEye[1],-h-1.50],mix(back.p,head.p,.90),58);
  cam=blend(cam,below,smoothRange(t,48.60,50.9));
  const under=view([-1.83,-2.34,-3.82-h],[.12*R,-.41,-h],53);
  cam=blend(cam,under,smoothRange(t,50.9,53.8));
  return cam;
}
// Uniform cubic B-spline in time: eye, gaze point and lens have continuous
// velocity and acceleration even where an offset stadium changes curvature.
function cameraTrack(g,aspect){
  const hz=6,frames=Array.from({length:duration*hz+1},(_,i)=>cameraPose(g,i/hz,aspect));
  return progress=>{
    const q=clamp(progress)*duration*hz,j=Math.floor(q),t=q-j,v=1-t;
    const weights=[v*v*v,(4-6*t*t+3*t*t*t),(1+3*t+3*t*t-3*t*t*t),t*t*t].map(w=>w/6);
    const samples=weights.map((_,i)=>frames[clamp(j+i-1,0,frames.length-1)]);
    const coordinate=(name,k)=>samples.reduce((sum,p,i)=>sum+weights[i]*(k===undefined?p[name]:p[name][k]),0);
    return {eye:[0,1,2].map(k=>coordinate('eye',k)),target:[0,1,2].map(k=>coordinate('target',k)),fov:coordinate('fov')};
  };
}
root.PortalPaperFilm={duration,geometry,animation,cameraTrack};
})(globalThis);
