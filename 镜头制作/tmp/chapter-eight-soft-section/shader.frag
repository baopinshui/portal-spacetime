#version 300 es
precision highp float;
in vec3 world;
in vec2 uv;
in float stress;
uniform vec3 cam;
uniform float mouthX,scale,radius,depth,ss;
uniform bool ghost;
out vec4 rgba;
vec3 palette(float x){
    vec3 a=vec3(.026,.098,.745),b=vec3(.02,.63,1.),c=vec3(.14,.91,.70),d=vec3(1.,.88,.12),e=vec3(1.,.055,.03);
    if(x<.5)return x<.25?mix(a,b,4.*x):mix(b,c,4.*x-1.);
    return x<.75?mix(c,d,4.*x-2.):mix(d,e,4.*x-3.);
}
bool outOfFace(float z){
    if(world.z>=z)return false;
    vec2 q=mix(cam.xy,world.xy,(cam.z-z)/(cam.z-world.z))-vec2(mouthX,0.);
    return dot(q,q)>radius*radius*scale*scale;
}
void main(){
    vec3 n=normalize(cross(dFdx(world),dFdy(world)));
    vec2 df=sqrt(dFdx(uv)*dFdx(uv)+dFdy(uv)*dFdy(uv));
    // The interior is the convex flat face chart. Test a crossing at each
    // actual seam; never clip the near-side material against a screen disc.
    if(outOfFace(depth*scale)||outOfFace(-depth*scale))discard;
    vec3 ray=normalize(cam-world);
    if(dot(n,ray)<0.)n=-n;
    vec3 base=palette(sqrt(stress/480.));
    vec3 light=normalize(vec3(-.4,.76,.52));
    float diffuse=.82+.18*max(0.,dot(light,n));
    float spec=pow(max(0.,dot(normalize(light+ray),n)),35.);
    if(ghost){
        float fresnel=pow(1.-max(0.,dot(n,ray)),2.5);
        float alpha=gl_FrontFacing?.175+.37*fresnel:.082+.17*fresnel;
        vec3 tint=mix(base,vec3(.70,.93,1.),.22+.56*fresnel)+.18*spec;
        rgba=vec4(tint*alpha,alpha);
    }else{
        vec3 col=base*diffuse+.027*spec;
        // Filter only constant-i, constant-j lines. Nothing follows a diagonal.
        vec2 f=abs(fract(uv+.5)-.5)/max(df,vec2(1.e-7));
        vec2 lines=(1.-smoothstep(vec2(.48*ss-.62),vec2(.48*ss+.62),f))*
                   (1.-smoothstep(vec2(.185),vec2(.48),df*ss));
        float ink=max(lines.x,lines.y);
        float dark=smoothstep(.10,.52,dot(base,vec3(.2126,.7152,.0722)));
        vec3 wire=mix(vec3(.47,.78,1.),vec3(.02,.06,.13),dark);
        col=mix(col,wire,ink*mix(.62,.68,dark));
        rgba=vec4(col,1.);
    }
}
