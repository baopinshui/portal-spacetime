// Time is relative to the same CPU epoch in both charts. Use the bounded
// periodic correction to a linear clock instead of subtracting large phases.
uniform vec4 uPulse[16]; // e, omega, local phase, common phase
uniform vec4 uPhase[16]; // z, sqrt(1-e^2), delta(local), delta(common)
float correction(float a,float z){return 2.*atan(z*sin(a),1.-z*cos(a));}
vec2 atLocal(int m,float t){
 vec4 p=uPulse[m];float b=uScaleMap[m].x,x=p.z+t*p.y;
 return vec2(b*(1.+p.x*cos(x)),-b*p.x*p.y*sin(x));
}
vec2 intoCommon(int m,float t){
 vec4 p=uPulse[m],S=uScaleMap[m];if(p.x==0.)return vec2(t*S.y+S.z,S.x);
 vec4 r=uPhase[m];float x=p.z+t*p.y;
 return vec2(S.z+(t+(correction(x,-r.x)-r.z)/p.y)*S.y/r.y,S.x*(1.+p.x*cos(x)));
}
vec4 fromCommon(int m,float t){
 vec4 p=uPulse[m],S=uScaleMap[m];if(p.x==0.)return vec4(S.x,S.w+S.x*t,0.,0.);
 vec4 r=uPhase[m];float w=S.x*r.y,h=w*t,a=p.w+p.y*h,c=cos(a),k=1./(1.-p.x*c);
 float l=S.x*r.y*r.y*k,H=-p.y*p.x*w*sin(a)*k;
 return vec4(l,S.w+h+(correction(a,r.x)-r.w)/p.y,H,-p.x*p.y*p.y*S.x*l*(c-p.x)*k);
}
