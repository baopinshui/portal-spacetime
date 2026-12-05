// Common-motion flat metric. Keep the same ADM frame interface and atlas.
struct PG{vec3 sc,beta;float N,L,normalW;};
PC pgControlB(int pair,float t){PC C=pmControls(2*pair+1,t);float det=uGluing[pair].y;C.a=glueFour(2*pair+1,vec4(0.,C.a),true).yzw;C.ad=glueFour(2*pair+1,vec4(0.,C.ad),true).yzw;C.w=det*glueFour(2*pair+1,vec4(0.,C.w),true).yzw;C.wd=det*glueFour(2*pair+1,vec4(0.,C.wd),true).yzw;return C;}
PC pgControlA(int pair,float t){PC C=pmControls(2*pair,t);C.a.z=-C.a.z;C.ad.z=-C.ad.z;C.w.xy=-C.w.xy;C.wd.xy=-C.wd.xy;return C;}
PG pgMetric(int pair,int chart,vec4 z){
 PG G;G.sc=vec3(1.);G.beta=vec3(0.);G.N=1.;G.L=1.;G.normalW=0.;bool rim=chart==3;
 if(uProperPairs[pair]==0){if(rim){float b=uParams.y-uParams.z*cos(z.y/uParams.z);G.sc=vec3(1.,abs(b),abs(uParams.x+b*cos(z.z)));}return G;}
 float s=rim?z.y:z.w,sg=chart==2?-1.:1.,x=clamp((s+HALFPI*uParams.z)/(PI*uParams.z),0.,1.),f=x*x*x*(10.+x*(-15.+6.*x));
 PC A=pgControlA(pair,z.x),B=pgControlB(pair,z.x);vec3 a=mix(A.a,B.a,f),w=mix(A.w,B.w,f),rho;
 if(!rim){rho=vec3(z.yz,sg*s);vec3 W=cross(w,rho);G.beta=vec3(W.xy,sg*W.z);G.normalW=G.beta.z;}
 else{float S=sin(s/uParams.z),b=uParams.y-uParams.z*cos(s/uParams.z),cb=cos(z.z),sb=sin(z.z),r=uParams.x+b*cb;vec3 er=vec3(cos(z.w),sin(z.w),0.),ef=vec3(-er.y,er.x,0.);rho=r*er+vec3(0.,0.,s*sb);vec3 W=cross(w,rho);float Wr=dot(W,er);G.sc=vec3(1.,abs(b),abs(r));G.beta=vec3(S*cb*Wr+sb*W.z,(-sb*Wr+S*cb*W.z)/b,dot(W,ef)/r);G.normalW=G.beta.x;}
 G.N=1.+dot(a,rho);G.L=G.N;return G;
}
vec4 pgCoord(PG G,vec4 k){float t=k.x/G.N;return vec4(t,k.yzw/G.sc-G.beta*t);}
vec4 pgFrame(PG G,vec4 k){return vec4(G.N*k.x,G.sc*(k.yzw+G.beta*k.x));}
bool pgInside(int chart,vec3 q){float L=HALFPI*uParams.z;return chart==3?(abs(q.x)<=L&&abs(q.y)<=HALFPI):(abs(q.z)<=L&&dot(q.xy,q.xy)<=uParams.x*uParams.x);}
