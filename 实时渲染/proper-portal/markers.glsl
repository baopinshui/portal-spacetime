// glyph=0 is the pair-colored plate; +/-1 is the raised letter on that side.
// A distance-tolerance hit lies outside the exact surface, so its z alone
// cannot reliably distinguish the plate from the lettering.
struct PD{float d;vec3 n;float glyph;};
PD pmBoxDistance(vec3 p,vec3 h){vec3 d=abs(p)-h,outer=max(d,vec3(0.));PD r;r.glyph=0.;r.d=length(outer)+min(max(d.x,max(d.y,d.z)),0.);if(length(outer)>1.e-12)r.n=normalize(outer)*sign(p);else{r.n=vec3(0.);int j=d.x>d.y?(d.x>d.z?0:2):(d.y>d.z?1:2);r.n[j]=p[j]<0.?-1.:1.;}return r;}
PD pmMarkerDistance(int row,vec3 p){vec4 info=obj(row,6),sz=obj(row,5);if(info.w<2.){PD r;r.glyph=0.;r.d=length(p)-sz.x;r.n=p/max(length(p),1.e-12);return r;}PD best=pmBoxDistance(p,vec3(sz.xy,sz.z*.24));float scale=sz.x/.19;int count=obj(row,7).y>.5?10:3,start=count==10?3:0;
 for(int part=0;part<2*count;part++){float side=part<count?-1.:1.;int stroke=start+part%count;vec4 bar=obj(uObjectCount,stroke),axis=obj(uObjectCount+1,stroke);vec2 ax=axis.xy*vec2(side,1.),perp=vec2(-ax.y,ax.x),d=p.xy-bar.xy*vec2(side,1.)*scale;vec3 q=vec3(dot(d,ax),dot(d,perp),p.z-side*sz.z*.62);PD candidate=pmBoxDistance(q,vec3(bar.zw*scale,sz.z*.38));if(candidate.d<best.d){best.d=candidate.d;best.n=vec3(candidate.n.x*ax+candidate.n.y*perp,candidate.n.z);best.glyph=side;}}return best;
}
void pmMarkerSteady(int row,vec4 X,vec4 K,inout float best){
 int m=int(obj(row,13).y+.5);vec3 offset=obj(row,14).xyz;PM base;vec4 first=pmLocate(m,X,base),rest=pmInverse(base,K);float w=length(base.w),rate=w*rest.x;vec3 axis=w>0.?base.w/w:vec3(0.,0.,1.),centre=axis*dot(axis,offset);float orbit=length(offset-centre),extent=length(obj(row,5).xyz*1.8),bound=length(rest.yzw)+abs(rate)*(length(offset)+extent);vec3 halfSize=orbit*sqrt(max(vec3(0.),1.-axis*axis))+extent;float lo,hi;
 if(!pmBox(vec4(0.,first.yzw),vec4(0.,rest.yzw),vec4(-FAR,centre-halfSize),vec4(FAR,centre+halfSize),best,lo,hi))return;
 float l=lo,glyph=0.;bool hit=false;vec4 local=first,dk=rest;vec3 point=vec3(0.),normal=vec3(0.);
 for(int step=0;step<uProperLimits.z;step++){if(l>hi||l>=best)break;local=vec4(first.x+l*rest.x,pmRotate(first.yzw+l*rest.yzw,axis,-rate*l));point=local.yzw-offset;PD measured=pmBoxDistance(point,obj(row,5).xyz*1.8);bool outer=measured.d>=.02;if(!outer)measured=pmMarkerDistance(row,point);
  if(measured.d<2.e-5){hit=true;normal=measured.n;glyph=measured.glyph;break;}float advance=max(2.e-6,.9*measured.d/max(bound,1.e-8));if(outer||obj(row,6).w<2.){vec3 vel=pmRotate(rest.yzw,axis,-rate*l)-cross(base.w,local.yzw)*rest.x;float M=2.*w*length(rest.yzw)*abs(rest.x)+rate*rate*(length(first.yzw)+hi*length(rest.yzw));advance=max(advance,.95*pmSeparatedSpan(measured.d,dot(measured.n,vel),M,hi-l+2.e-6));}l+=advance;
 }
 if(hit){PM P=pmAt(m,local.x);dk=vec4(rest.x,pmRotate(rest.yzw,axis,-rate*l)-cross(base.w,local.yzw)*rest.x);vec4 U=vec4(1.,cross(P.w,local.yzw));float n2=-pmDot(U,U);nearestRow=row;nearestPosition=point;nearestAttachedGlyph=glyph;nearestNormal=normal;nearestDirection=dk.yzw;nearestReading=local.x;nearestAttached=true;nearestAttachedU=n2>0.?P.F*(U*inversesqrt(n2)):vec4(0.);best=l;}
}
void pmMarkerHit(int row,vec4 X,vec4 K,inout float best){int m=int(obj(row,13).y+.5);if(uProperSteady[m]!=0){pmMarkerSteady(row,X,K,best);return;}vec3 offset=obj(row,14).xyz;float lo=FAR,hi=-FAR,a,b;vec4 info=uProperRanges[m];if(pmTube(m,X,K,best,a,b)){lo=a;hi=b;}
 if(uProperMeta[m].x<.5)for(int side=0;side<uProperPasses;side++){float tau=info.z+float(side)*(info.y-1.)*info.w;PM P=pmAt(m,tau);vec4 p=pmInverse(P,X-P.z),k=pmInverse(P,K);if(boxInterval(p.yzw-offset,k.yzw,obj(row,5).xyz*1.8,a,b)){if(abs(k.x)>1.e-10){float edge=-p.x/k.x;bool lower=(side==1)==(k.x>0.);if(lower)a=max(a,edge);else b=min(b,edge);}else if((side==0&&p.x>0.)||(side==1&&p.x<0.))b=-1.;if(b>=a){lo=min(lo,a);hi=max(hi,min(b,best));}}}
 if(hi<lo)return;float l=lo;
 for(int step=0;step<uProperLimits.z;step++){if(l>hi||l>=best)break;PM P;vec4 local=pmLocate(m,X+l*K,P);vec3 p=local.yzw-offset;PD measured=pmBoxDistance(p,obj(row,5).xyz*1.8);bool outer=measured.d>=.02;if(!outer)measured=pmMarkerDistance(row,p);float d=measured.d;vec4 dk=pmCoordinateK(P,local.yzw,K);
  if(d<2.e-5){vec3 n=measured.n;vec4 U=vec4(1.+dot(P.a,local.yzw),cross(P.w,local.yzw));float n2=-pmDot(U,U);nearestRow=row;nearestPosition=p;nearestAttachedGlyph=measured.glyph;nearestNormal=n;nearestDirection=dk.yzw;nearestReading=local.x;nearestAttached=true;nearestAttachedU=n2>0.?P.F*(U*inversesqrt(n2)):vec4(0.);best=l;return;}
  float limit=min(hi-l+2.e-6,.4/max(length(K),1.e-5)),advance=max(2.e-6,min(limit,d/max(2.*length(dk.yzw),1.e-6)));if(outer||obj(row,6).w<2.)advance=max(advance,pmSupportSpan(m,P,local.yzw,K,dk,d,dot(measured.n,dk.yzw),limit));l+=advance;
 }
}

