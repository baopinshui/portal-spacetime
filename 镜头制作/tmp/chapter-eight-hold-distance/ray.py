from reset import *
def shader():
    s=orbit.align_faces(shot.build_original())
    s=s.replace('const vec3 uParams=vec3(2.,.3,.1909859317102744);','uniform vec3 uParams;')
    s=s.replace('const vec3 cA=vec3(-8.9,-3.18,0),cB=vec3(-8.9,4.82,0);','uniform vec3 cA,cB;uniform mat3 Arot,Brot;')
    s=s[:s.index('Hit exterior(')]+(work/'cut.glsl').read_text()+"""
vec3 toCommon(int m,vec3 v){return v*(m==0?Arot:Brot);}
vec3 toWorld(int m,vec3 v){return (m==0?Arot:Brot)*v;}
uniform bool showCaps;
Hit exterior(Leg a,int skip,float path){
    Hit h=Hit(FAR,-1,vec3(0));
    if(a.d.y<0.)h=Hit((-3.5-a.p.y)/a.d.y,0,vec3(0,1,0));
    for(int i=1;i<5;i++)boxHit(a,obj(i,0).yzw,obj(i,5).xyz,i,h);
    for(int i=5;i<(showCaps?12:8);i++)roundHit(a,obj(i,0).yzw,0.,obj(i,5).x,i,h);
    for(int m=0;m<2;m++){
        vec3 center=m==0?cA:cB;
        vec3 p=toCommon(m,a.p-center),d=toCommon(m,a.d);
        Leg b=Leg(vec3(p.x,p.z,-p.y),vec3(d.x,d.z,-d.y),0.,dot(d.xy,d.xy),0.,false);
        Hit label=Hit(h.t,-1,vec3(0));
        plate(b,12+m,label);
        if(label.row>=0){h=label;h.n=toWorld(m,vec3(h.n.x,-h.n.z,h.n.y));}
        if(m==skip)continue;
        if(uParams.y>0.)roundHit(b,vec3(0.),uParams.x,uParams.y,14+m,h);
        else if(d.z!=0.){
            float t=-p.z/d.z;
            vec2 q=p.xy+t*d.xy;
            if(t>0.&&t<h.t&&dot(q,q)<4.)h=Hit(t,14+m,vec3(0.));
        }
    }
    if(movingBlock){part(a.p,a.d,0,path,h);part(a.p,a.d,1,path,h);}
    return h;
}
""" + s[s.index('vec3 localFrame('):s.index('// The two tangents')]+s[s.index('void enter('):s.index('void main(){')]
    s=s.replace('float side=row==12?-1.:1.;','float side=-1.;').replace('float roll=row==12?1.:-1.;','float roll=1.;')
    s=s.replace('nearestPosition=localFrame(hit.row,p-obj(hit.row,0).yzw);','''nearestPosition=localFrame(hit.row,p-obj(hit.row,0).yzw);
    if(hit.row>=12)nearestPosition=toCommon(hit.row-12,p-(hit.row==12?cA:cB))-vec3(0.,(2.7+uParams.y)*(hit.row==12?1.:-1.),0.);''')
    s=s.replace('nearestReading=time*.2*(time>0.?(p.y-horizon)/25.:1.);','nearestReading=time-(distance+hit.t)*invC;')
    s=s.replace('if(m==1&&t>0.)t*=33./25.;','').replace('if(m==1&&t>0.)t*=25./33.;','')
    s=s.replace('uniform float uTanHalfFov,uStep,time5;', 'uniform float uTanHalfFov,uStep;')
    return s+(work/'transport.glsl').read_text()
