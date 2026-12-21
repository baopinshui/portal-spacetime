#version 430
out vec4 frag;
uniform float size;
float hash(vec2 p) {
    vec3 p3=fract(p.xyx*vec3(.1031,.1030,.0973));
    p3+=dot(p3,p3.yzx+33.33);
    return fract((p3.x+p3.y)*p3.z);
}
float noise(vec2 uv){
    vec2 p=floor(uv),q=fract(uv);
    q=q*q*(3.-2.*q);
    return mix(mix(hash(p),hash(p+vec2(1,0)),q.x),mix(hash(p+vec2(0,1)),hash(p+1.),q.x),q.y);
}
float sq(float x){return x*x;}
void main(){
    vec2 p=(gl_FragCoord.xy/size-.5)*16.;
    vec2 tile=floor(p),q=fract(p);
    vec2 border=.5-abs(q-.5);
    float r=length(p),az=atan(p.y,p.x)/6.2831853;
    float grain=.5*noise(p*3.)+.3*noise(p*16.)+.2*noise(p*54.);
    float s=hash(tile);
    float iron=.73+.18*s+.27*grain+.09*hash(p);
    vec3 bright=vec3(.35,.408,.437);
    vec3 dark=vec3(.061,.093,.129);
    vec3 base=mix(bright,dark,mod(tile.x+tile.y,2.))*iron;
    float edge=min(border.x,border.y);
    base*=.53+.47*smoothstep(.0,.046,edge);
    base+=vec3(.11,.137,.148)*exp(-sq((edge-.012)*329.));
    base=mix(vec3(.012,.016,.022),base,smoothstep(.003,.008,edge));
    float bolt=length(border-.046);
    base=mix(base,vec3(.014,.022,.031),1.-smoothstep(.010,.015,bolt));
    base+=.2*exp(-sq((bolt-.014)*433.));
    vec3 ochre=vec3(.88,.414,.049);
    float scale=abs(fract(az*96.+.5)-.5);
    if(r<3.74&&r>3.355) {
        if(abs(r-3.704)<.009||abs(r-3.575)<.021)base=mix(base,ochre,.97);
        if(r<3.504&&abs(fract(az*48.)-.5)<.08)base=ochre;
    }
    if(abs(r-2.43)<.016||abs(r-2.75)<.004)base=vec3(.029,.038,.045);
    if(r>2.445&&r<2.546&&fract(az*72.+r*1.6)<.51)base=mix(base,vec3(.952,.52,.132),.94);
    if(abs(r-2.665)<.021 && fract(az*8.+.135)<.27)base=vec3(1.13,.77,.32);
    if(r>2.06 && r<2.74){
        base+=vec3(.68,.195,.012)*exp(-(r-2.17)*7.1);
    }
    base*=.73+.24*cos(p.x*.67+p.y*.92);
    frag=vec4(base,1.);
}

