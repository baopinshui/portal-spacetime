"""Update the retained scalar orbit specialization to the new developed face."""
from pathlib import Path
R=Path(__file__).resolve().parents[1]
old='''   float s=z.w,S=sin(s/uParams.z),C=cos(s/uParams.z),b=uParams.y-uParams.z*C,sg=chart==2?-1.:1.;
   float u=clamp((s+HALFPI*uParams.z)/(PI*uParams.z),0.,1.),f=u*u*u*(10.+u*(-15.+6.*u)),df=30.*u*u*(1.-u)*(1.-u)/(PI*uParams.z);
   float a0=-uElasticOrbit.z*uElasticOrbit.z/uElasticGeometry.x,w0=-uElasticOrbit.x*uElasticOrbit.z/uElasticGeometry.x,a=f*a0,w=f*w0,wp=df*w0,L=1.+a*z.y;
   float bx=w*sg*b,bs=-sg*S*w*z.y,N2=max(L*L-w*w*z.y*z.y*C*C,1.e-12),kt=(bx*p.y+bs*p.w-p.x)/N2,vx=p.y-bx*kt,vs=p.w-bs*kt,Kz=-w*z.y*kt+sg*S*vs;
   dz=vec4(kt,vx,p.z,vs);
   dp=vec4(0.,-kt*w*Kz-L*a*kt*kt,0.,kt*(p.y*(w*sg*S+wp*sg*b)-Kz*wp*z.y)-L*kt*kt*df*a0*z.y-kt*w*z.y*sg*(C/uParams.z)*vs);'''
new='''   float s=z.w,sg=chart==2?-1.:1.;
   float u=clamp((s+HALFPI*uParams.z)/(PI*uParams.z),0.,1.),f=u*u*u*(10.+u*(-15.+6.*u)),df=30.*u*u*(1.-u)*(1.-u)/(PI*uParams.z);
   float a0=-uElasticOrbit.z*uElasticOrbit.z/uElasticGeometry.x,w0=-uElasticOrbit.x*uElasticOrbit.z/uElasticGeometry.x,a=f*a0,w=f*w0,wp=df*w0,L=1.+a*z.y;
   float bx=sg*w*s,bs=-sg*w*z.y,kt=(bx*p.y+bs*p.w-p.x)/(L*L);
   dz=vec4(kt,p.y-bx*kt,p.z,p.w-bs*kt);
   dp=vec4(0.,-sg*w*p.w*kt-L*a*kt*kt,0.,sg*kt*((w+s*wp)*p.y-wp*z.y*p.w)-L*df*a0*z.y*kt*kt);'''
paths=[R/'elastic-view/orbit.js',R/'portal_realtime_v3_3.html',*list((R/'elastic-view').glob('newmetric-*/solid.frag'))]
for p in paths:
    s=p.read_text(encoding='utf8');n=s.count(old)
    if not n:
        assert new in s,p;continue
    assert n==(2 if p.suffix=='.html' else 1),(p,n)
    p.write_text(s.replace(old,new),encoding='utf8',newline='\n');print(p,n)
old_branch='if(chart==3||uElasticGeometry.w>.5){pgFlowGeneral(pair,chart,z,p,dz,dp);return;}'
new_branch='''if(chart==3){pgFlowGeneral(pair,chart,z,p,dz,dp);return;}
   if(uElasticGeometry.w>.5){
    float u=clamp((z.w+HALFPI*uParams.z)/(PI*uParams.z),0.,1.),f=u*u*u*(10.+u*(-15.+6.*u)),df=30.*u*u*(1.-u)*(1.-u)/(PI*uParams.z);
    float w0=uElasticOrbit.w*uInvC,w=w0*f,J=z.z*p.y-z.y*p.z,kt=w*J-p.x;
    dz=vec4(kt,p.y-w*z.z*kt,p.z+w*z.y*kt,p.w);
    dp=vec4(0.,-w*p.z*kt,w*p.y*kt,w0*df*J*kt);return;
   }'''
for p in paths:
    s=p.read_text(encoding='utf8');n=s.count(old_branch)
    if n:p.write_text(s.replace(old_branch,new_branch),encoding='utf8',newline='\n');print('roll specialization',p,n)
    else:assert new_branch in s,p
for p in paths:
    p.write_text(p.read_text(encoding='utf8'),encoding='utf8',newline='\n')
