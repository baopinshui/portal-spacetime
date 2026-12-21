// glyph=0 is the pair-colored plate; +/-1 is the raised letter on that side.
// A distance-tolerance hit lies outside the exact surface, so its z alone
// cannot reliably distinguish the plate from the lettering.
struct PD{float d;vec3 n;float glyph;};
PD pmBoxDistance(vec3 p,vec3 h){vec3 d=abs(p)-h,outer=max(d,vec3(0.));PD r;r.glyph=0.;r.d=length(outer)+min(max(d.x,max(d.y,d.z)),0.);if(length(outer)>1.e-12)r.n=normalize(outer)*sign(p);else{r.n=vec3(0.);int j=d.x>d.y?(d.x>d.z?0:2):(d.y>d.z?1:2);r.n[j]=p[j]<0.?-1.:1.;}return r;}
PD pmMarkerDistance(int row,vec3 p){vec4 info=obj(row,6),sz=obj(row,5);if(info.w<2.){PD r;r.glyph=0.;r.d=length(p)-sz.x;r.n=p/max(length(p),1.e-12);return r;}PD best=pmBoxDistance(p,vec3(sz.xy,sz.z*.24));float scale=sz.x/.19;int count=obj(row,7).y>.5?10:3,start=count==10?3:0;
 for(int part=0;part<2*count;part++){float side=part<count?-1.:1.;int stroke=start+part%count;vec4 bar=obj(uObjectCount,stroke),axis=obj(uObjectCount+1,stroke);vec2 ax=axis.xy*vec2(side,1.),perp=vec2(-ax.y,ax.x),d=p.xy-bar.xy*vec2(side,1.)*scale;vec3 q=vec3(dot(d,ax),dot(d,perp),p.z-side*sz.z*.62);PD candidate=pmBoxDistance(q,vec3(bar.zw*scale,sz.z*.38));if(candidate.d<best.d){best.d=candidate.d;best.n=vec3(candidate.n.x*ax+candidate.n.y*perp,candidate.n.z);best.glyph=side;}}return best;
}
bool pmMarkerTube(int row,int m,vec4 X,vec4 K,float cutoff,out float lo,out float hi){if(uProperMeta[m].x>.5){vec3 v=uProperCycle[m].yzw/uProperCycle[m].x;X.yzw-=v*X.x;K.yzw-=v*K.x;}return pmBox(X,K,obj(row,16),obj(row,17),cutoff,lo,hi);}
// Affine tails are ordinary host-generated object segments.
void pmMarkerHit(int row,vec4 X,vec4 K,inout float best){int m=int(obj(row,13).y+.5);vec3 offset=obj(row,14).xyz;float lo=FAR,hi=-FAR,a,b;vec4 info=uProperRanges[m];if(pmMarkerTube(row,m,X,K,best,a,b)){lo=a;hi=b;}
 if(hi<lo)return;float l=lo,tauSeed=0.;
 // A steady centre has affine Fermi time. Evaluate its frame once; transport
 // local points and tangents by Rodrigues rotation inside the shared query.
 // Reuse the ray's storage for the local affine ray. Its world values are
 // no longer needed in this branch.
 bool steady=uProperSteady[m]!=0;vec3 omega=vec3(0.),axis=vec3(0.,0.,1.);float rate=0.,curvature=0.;
 if(steady){PM base;X=pmLocate(m,X+lo*K,base);K=pmInverse(base,K);omega=base.w;float w=length(omega);if(w>0.)axis=omega/w;rate=w*K.x;curvature=2.*w*length(K.yzw)*abs(K.x)+rate*rate*(length(X.yzw)+(hi-lo)*length(K.yzw));}
 for(int step=0;step<uProperLimits.z;step++){if(l>hi||l>=best)break;PM P;vec4 local,dk;
  if(steady){float t=l-lo;local=vec4(X.x+t*K.x,pmRotate(X.yzw+t*K.yzw,axis,-rate*t));dk=vec4(K.x,pmRotate(K.yzw,axis,-rate*t)-cross(omega,local.yzw)*K.x);}
  else{local=pmLocateSeed(m,X+l*K,P,tauSeed,step>0&&uProperMeta[m].y<.5);dk=pmCoordinateK(P,local.yzw,K);}
  vec3 p=local.yzw-offset;PD measured=pmBoxDistance(p,obj(row,5).xyz*1.8);bool outer=measured.d>=.02;if(!outer)measured=pmMarkerDistance(row,p);float d=measured.d;
  if(d<2.e-5){if(steady)P=pmAt(m,local.x);vec3 n=measured.n;vec4 U=vec4(1.+dot(P.a,local.yzw),cross(P.w,local.yzw));float n2=-pmDot(U,U);nearestRow=row;nearestPosition=p;nearestAttachedGlyph=measured.glyph;nearestNormal=n;nearestDirection=dk.yzw;nearestReading=local.x;nearestAttached=true;nearestAttachedU=n2>0.?P.F*(U*inversesqrt(n2)):vec4(0.);best=l;return;}
  float limit=steady?hi-l+2.e-6:min(hi-l+2.e-6,.4/max(length(K),1.e-5)),advance=max(2.e-6,min(limit,d/max(2.*length(dk.yzw),1.e-6)));if(outer||obj(row,6).w<2.)advance=max(advance,steady?.95*pmSeparatedSpan(d,dot(measured.n,dk.yzw),curvature,limit):pmSupportSpan(m,P,local.yzw,K,dk,d,dot(measured.n,dk.yzw),limit));l+=advance;tauSeed=local.x+dk.x*advance;
 }
}

