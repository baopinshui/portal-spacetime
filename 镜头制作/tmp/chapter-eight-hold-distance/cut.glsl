// In the thin limit the two image domains partition the same material cube.
// Behind A keep rho>R, in front of B keep rho<R. There is no lid at z=0.
uniform float blockZ,halfEdge,beta,invC;
uniform bool movingBlock;
vec3 bodyP,bodyN,bodyD;
bool fresh;
void part(vec3 pos,vec3 dir,int m,float path,inout Hit hit){
    // After separation the particles keep their inertial centres while the
    // restored rims lift both mouths off the floor by their minor radius.
    vec3 o=pos-(m==0?cA:cB)+vec3(0.,uParams.y,0.);
    float vz=m==0?-beta:beta;
    // The rest-space position of the centre at emission is shifted by -v*path/c.
    vec3 center=vec3(-2.,0.,(m==0?blockZ:-blockZ)-vz*path);
    vec3 r=o-center;
    vec3 world=dir;
    dir.z+=vz;
    vec3 invD=mix(1./dir,vec3(0.),equal(dir,vec3(0.)));
    if(any(bvec3(dir.x==0.&&abs(r.x)>halfEdge,dir.y==0.&&abs(r.y)>halfEdge,dir.z==0.&&abs(r.z)>halfEdge)))return;
    vec3 lo=(-halfEdge-r)*invD,hi=(halfEdge-r)*invD;
    vec3 b=mix(min(lo,hi),vec3(-FAR),equal(dir,vec3(0.)));
    vec3 e=mix(max(lo,hi),vec3(FAR),equal(dir,vec3(0.)));
    float near=max(b.x,max(b.y,b.z)),far=min(e.x,min(e.y,e.z));
    if(far<=0.||near>far||near>=hit.t)return;
    vec3 n;float t=near;
    vec3 q=o+near*world;
    bool inDisk=dot(q.xy,q.xy)<4.;
    bool side=near>0.&&(m==0?(q.z>=0.||!inDisk):(q.z>0.&&inDisk));
    if(side){
        n=-sign(dir)*(near==b.x?vec3(1,0,0):near==b.y?vec3(0,1,0):vec3(0,0,1));
    }else{
        // The cylinder wall itself, with opposite outward normals on the two pieces.
        vec2 roots=quadraticRoots(dot(dir.xy,dir.xy),dot(dir.xy,o.xy),dot(o.xy,o.xy)-4.);
        t=m==0?roots.y:roots.x;
        if(t<=0.||t>=hit.t||t<near||t>far)return;
        q=o+t*world;
        if((m==0?q.z:-q.z)>0.)return;
        n=vec3(q.xy*(m==0?-.5:.5),0.);
    }
    hit=Hit(t,16,n);
    vec3 basis=m==0?vec3(1.):vec3(1.,-1.,-1.);
    bodyN=n*basis;bodyD=normalize(dir*basis);bodyP=(r+t*dir)*basis;fresh=!side;
}
vec3 blockColor(float path,Hit hit){
    vec3 sun=unit(vec3(-.4,.85,.3));
    float fp=(path+hit.t)*uTanHalfFov/uResolution.x;
    vec3 base=boxChecker(bodyP,bodyN,vec3(halfEdge),vec3(.98,.184,.038),fp/max(abs(dot(bodyN,bodyD)),.12));
    if(fresh)base=vec3(1.,.59,.18);
    return shadeLit(base,bodyN,bodyD,path+hit.t,.58,sun);
}
