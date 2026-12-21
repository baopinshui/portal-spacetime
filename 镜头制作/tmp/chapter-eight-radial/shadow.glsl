uniform sampler2DShadow depthLight;
uniform vec3 eye;
uniform int pass;
float shade(vec3 p,vec3 n) {
    vec2 q=(p.xy+p.z*vec2(.48,.63))/vec2(3180.,2385.)+.5;
    if(min(min(q.x,q.y),min(1.-q.x,1.-q.y))<.005)return 1.;
    float z=.5-(p.z+3.2)/5400.;
    float sum=0.;
    for(int i=0;i<9;i++){
        float a=float(i)*2.39996323;
        vec2 d=vec2(cos(a),sin(a))*sqrt(float(i))/vec2(1900.,1425.);
        sum+=texture(depthLight,vec3(q+d,z));
    }
    return .62+.38*sum/9.;
}
