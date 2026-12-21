#version 430
// Inertial sky. Equal area map of the upper hemisphere.
uniform float size;
out vec4 frag;
float hash(vec2 v) {
    vec3 p=fract(vec3(v.xyx)*vec3(.1031,.1030,.0973));
    p+=dot(p,p.yzx+33.33);
    return fract((p.x+p.y)*p.z);
}
float noise(vec2 q) {
    vec2 v=floor(q),w=fract(q);
    w=w*w*(3.-2.*w);
    return mix(mix(hash(v),hash(v+vec2(1,0)),w.x),
               mix(hash(v+vec2(0,1)),hash(v+1.),w.x),w.y);
}
float fbm(vec2 q) {
    float f=0.,a=.48;
    for(int i=0;i<8;i++){
        f+=a*noise(q);
        q=mat2(1.68,1.19,-1.19,1.68)*q+vec2(7.25,3.51);
        a*=.553;
    }
    return f;
}
vec3 stars(vec2 q, float grid, float sigma, float prob) {
    q=q*grid;
    vec2 cell=floor(q);
    float f=hash(cell+3.);
    if(f>prob)return vec3(0.);
    vec2 xy=(fract(q)-.14-.72*vec2(hash(cell+13.83),hash(cell+17.5)))/grid;
    float r2=dot(xy,xy)/(sigma*sigma);
    float temp=hash(cell+46.);
    vec3 c=mix(vec3(.50,.71,1.),vec3(1.,.675,.33),temp*temp);
    float b=(.4+2.*pow(f/prob,4.))*(exp(-r2)+.054*exp(-r2*.0625));
    return c*b;
}
float sq(float x){return x*x;}
void main(){
    vec2 q=2.*gl_FragCoord.xy/size-1.;
    vec2 p=mat2(.82534,.56464,-.56464,.82534)*q;
    float z=1.-dot(p,p);
    float band=p.y-.115+.051*sin(p.x*6.);
    float d=fbm(p*5.7+11.2);
    float gas=fbm(p*12.+2.7*d);
    float dust=fbm(p*24.-d*4.8);
    float l=band+.36*(d-.53)+.078*(gas-.5);
    float haze=exp(-sq(l*4.2));
    float mist=exp(-sq(l*9.5));
    float lane=exp(-sq((l+.021-.11*(dust-.5))*25.));
    float density=pow(.42+gas,3.6);
    vec3 dim=vec3(.0015,.0048,.0156);
    vec3 sky=dim+vec3(.004,.007,.018)*pow(d+.56,3.4);
    vec3 cloud=mix(vec3(.052,.193,.32),vec3(.195,.089,.22),smoothstep(-.34,.33,p.x+.34*(gas-.48)));
    sky+=cloud*density*(.47*haze+.55*mist)*(.31+.69*dust);
    sky+=vec3(.5,.35,.275)*mist*pow(dust+.34,5.)*pow(gas+.28,3.);
    sky*=1.-.88*lane;
    sky+=stars(q,420.,.00047,.17)*(.17+haze*.32);
    sky+=stars(q,208.,.00059,.14)*(.5+haze*.6);
    sky+=stars(q,97.,.00083,.091)*2.2;
    sky+=stars(q,25.,.00133,.073)*5.8;
    // A warm beacon with a compact photosphere and a faint aureole.
    float r=length(q-vec2(.304,-.172));
    sky+=vec3(1.,.64,.30)*(.065*exp(-r*12.)+.83*exp(-r*84.)+8.*exp(-sq(r/.0045)));
    sky=mix(sky,vec3(.135,.122,.113),exp(-abs(z)*13.));
    frag=vec4(sky,1.);
}

