vec3 sampleDust(int j,int i,float s){
    return textureLod(tube,vec2((.5+48.*(s+.3)/.6)/49.,(float(j*33+i)+.5)/(33.*22.)),0.).xyz;
}
float dustFraction(vec4 x,int j,int i){
    float u=(.5+48.*(x.w+.3)/.6)/49.;
    vec4 ref=textureLod(tube,vec2(u,(21.*33.+.5)/(33.*22.)),0.);
    return ((x.x-ref.x)+ref.w)-textureLod(tube,vec2(u,(float(j*33+i)+.5)/(33.*22.)),0.).w;
}
bool throatDust(vec4 from,vec4 to,vec3 slopes,vec3 finalSlopes,out vec4 point){
    if(max(abs(from.y),abs(from.z))>.6+length(to.yz-from.yz)||from.x<6.34)return false;
    vec2 side;
    vec2 seg=slab(from.yz,to.yz-from.yz,side);
    seg.y=min(seg.y,1.);
    if(seg.x>seg.y||seg.y<=0.)return false;
    vec4 l=mix(from,to,seg.x),r=mix(from,to,seg.y);
    float best=2.;
    for(int j=0;j<JMAX;j++){
        float low=dustFraction(l,j,0),high=dustFraction(l,j,M);
        float x=seg.x;
        int i=0;
        float f=0.;
        vec3 normal=vec3(side.x,0.,-side.y);
        if(low<0.||high>0.){
            i=low<0.?0:M;
            float a=i==0?low:high,b=dustFraction(r,j,i);
            if(a*b>0.)continue;
            float u=a/(a-b);
            float residual=dustFraction(mix(l,r,u),j,i);
            x=mix(seg.x,seg.y,u+residual/(a-b));
            normal=vec3(0.,i==0?-1.:1.,0.);
        }else{
            if(x<=0.)continue;
            for(int k=16;k>0;k/=2)if(dustFraction(l,j,i+k)>0.)i+=k;
            float a=dustFraction(l,j,i),b=dustFraction(l,j,i+1);
            f=a/(a-b);
        }
        if(x>=best||x<0.||x>1.)continue;
        best=x;
        point=mix(from,to,x);
        vec3 info=sampleDust(j,i,point.w);
        if(f>0.)info=mix(info,sampleDust(j,i+1,point.w),f);
        float u=(point.w+.3)/.6;
        float N=1.-point.w*mix(1./RA,1./(RA+8.),u*u*u*(10.+u*(-15.+6.*u)));
        vec3 dir=normalize(mix(slopes,finalSlopes,x));
        recordHit(j,(float(i)+f)/32.,vec2(point.y,-point.z),normal,vec3(dir.x,-dir.z,-dir.y),info.z,RA*N,info.y,sqrt((info.z-RA*N)*(info.z+RA*N)));
    }
    return best<=1.;
}
