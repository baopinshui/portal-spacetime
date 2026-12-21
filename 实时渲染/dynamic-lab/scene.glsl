// The palette, lighting, checker filtering, sky and clock typography are inherited
// verbatim from v3.3; the props are repeated around the four experimental pairs.
float sphereHit(vec3 ro,vec3 rd,vec3 c,float rad){vec3 q=ro-c;float b=dot(q,rd),d=b*b-dot(q,q)+rad*rad;if(d<0.)return 1e5;float t=-b-sqrt(d);return t>.00001?t:1e5;}
float boxHit(vec3 ro,vec3 rd,vec3 c,vec3 h,out vec3 normal){vec3 inv=(2.*step(vec3(0.),rd)-1.)/max(abs(rd),vec3(1e-10)),q=ro-c,a=(-h-q)*inv,b=(h-q)*inv,lo=min(a,b),hi=max(a,b);float t=max(lo.x,max(lo.y,lo.z)),end=min(hi.x,min(hi.y,hi.z));normal=vec3(0.);if(t<.00001||t>end)return 1e5;normal=lo.x>=lo.y&&lo.x>=lo.z?vec3(-sign(rd.x),0.,0.):lo.y>=lo.z?vec3(0.,-sign(rd.y),0.):vec3(0.,0.,-sign(rd.z));return t;}
void sceneSphere(vec3 ro,vec3 rd,vec3 c,float rad,vec3 base,inout float best,inout vec3 color){float t=sphereHit(ro,rd,c,rad);if(t>=best)return;vec3 n=(ro+t*rd-c)/rad;float stripes=step(0.,sin(atan(n.z,n.x)*12.)*sin(acos(clamp(n.y,-1.,1.))*10.));color=shade(base*mix(.22,1.,stripes),n,rd,t,.24);best=t;}
void sceneBox(vec3 ro,vec3 rd,vec3 c,vec3 h,vec3 base,bool clock,float time,inout float best,inout vec3 color){vec3 n;float t=boxHit(ro,rd,c,h,n);if(t>=best)return;vec3 p=ro+t*rd-c;float footprint=max(.001,t*.002)/max(abs(dot(n,rd)),.12);vec3 b=clock?clockColor(p,n,h,time-t,base,footprint):boxChecker(p,n,h,base,footprint);color=shade(b,n,rd,t,.65);best=t;}
float scene(vec3 ro,vec3 rd,float time,out vec3 color){float best=1e5;float ground=-R()-aa()-1.2;
 if(rd.y<-.000001){float t=(ground-ro.y)/rd.y;if(t>0.){vec3 p=ro+t*rd;float cell=.75*R(),width=max(.0001,2.*t*uFov/(uResolution.y*cell*max(abs(rd.y),.08)));vec2 uv=p.xz/cell,lo=1.-abs(mod(uv-width*.5,2.)-1.),hi=1.-abs(mod(uv+width*.5,2.)-1.),wave=clamp((hi-lo)/width,-1.,1.);float checker=.5-.5*wave.x*wave.y;vec3 quad=p.x>=0.?(p.z>=0.?vec3(.90,.15,.09):vec3(.46,.10,.86)):(p.z>=0.?vec3(.60,.82,.04):vec3(.02,.57,.76));vec3 base=quad*mix(.20,.52,checker);color=shade(base,vec3(0,1,0),rd,t,.8);best=t;}}
 for(int i=0;i<uCounts.x;i++){vec3 c=center(i,0.);float rad=.22*R();
 sceneSphere(ro,rd,c+vec3(1.2,ground+.68,4.),.68,i%2==0?vec3(.94,.29,.16):vec3(.21,.84,.38),best,color);
 sceneBox(ro,rd,c+vec3(-1.2,ground+1.2,5.6),vec3(.45,1.2,.45),i%2==0?vec3(.41,.33,.91):vec3(.16,.75,.88),false,time,best,color);
 sceneBox(ro,rd,c+vec3(0.,ground+.6,7.2),vec3(1.,.6,.38),vec3(.87,.83,.16),true,time,best,color);
 // Static plinths stay outside the entire swept mouth volume.
 sceneBox(ro,rd,c+vec3(0.,ground+.3,0.),vec3(R()+aa()+.25,.3,aa()+.5),tint(i/2)*.8,false,time,best,color);
 sceneSphere(ro,rd,c+vec3(-R()-aa()-.38,R()+aa()+.65,0.),rad,tint(i/2),best,color);
 sceneSphere(ro,rd,c+vec3(R()+aa()+.38,R()+aa()+.65,0.),rad,i%2==0?vec3(.95,.38,.17):vec3(.26,.86,.46),best,color);
 }
 return best;
}
