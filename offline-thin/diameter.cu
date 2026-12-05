// Per unit reference mass. The assembled free-boundary equations give
// d <p>/dt = <bulk force> + e_s <seam force>. The energy is canonical.
extern "C" __global__ void balances(const int* ids,const V* grads,const Node* nodes,
    const Point* points,double* out,int ne){
    int e=blockIdx.x*blockDim.x+threadIdx.x;
    if(e>=ne)return;
    M F{};F(1,1)=1;
    double s[3];int positive=0;
    for(int j=0;j<3;j++){
        Node n=nodes[ids[3*e+j]];s[j]=n.q[2];positive+=s[j]>0;
        F=F+outer(n.q,grads[3*e+j]);
    }
    Dual f=triangle_fraction(s);V p{},bulk{};
    double energy=0,dL=0;
    Material par;par.eps=run_eps;
    for(int j=0;j<3;j++){
        Node n=nodes[ids[3*e+j]];Point z=points[3*e+j];
        for(int side=0;side<2;side++){
            if((side==0 && positive==0)||(side==1 && positive==3))continue;
            double weight=(side==0?f.val:1-f.val)/3;
            Eval a=evaluate(F,M{},n.q,n.v,z.Z,z.heat,par,side==1,run_speed,run_radius,0);
            p=p+a.momentum*weight;bulk=bulk+a.metricForce*weight;
            energy+=weight*(dot(a.momentum,n.v)-a.lagrangian);
            if(positive>0 && positive<3)dL+=(side==0?1.:-1.)*a.lagrangian/3;
        }
    }
    double* row=out+6*e;
    row[0]=p[0];row[1]=p[2];row[2]=bulk[0];row[3]=bulk[2];
    row[4]=dL*(f.d[0]+f.d[1]+f.d[2]);row[5]=energy;
}

// Pure-side probes, located in the deformed mesh. n is the unit normal to
// s(A,t)=0 in reference space and U=-v_s/|grad_A s| is its material speed.
extern "C" __global__ void sample_traces(const int* ids,const V* grads,const Node* nodes,
    const Point* points,const int* cells,const V* bary,double* rows,int count){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i>=count)return;
    int e=cells[i];double* r=rows+8*i;
    if(e<0){for(int j=0;j<8;j++)r[j]=nan("");return;}
    M F{},Z{};F(1,1)=1;V q{},v{};double heat=0;
    for(int j=0;j<3;j++){
        double b=bary[i][j];Node n=nodes[ids[3*e+j]];Point z=points[3*e+j];
        F=F+outer(n.q,grads[3*e+j]);
        q=q+n.q*b;v=v+n.v*b;Z=Z+z.Z*b;heat+=b*z.heat;
    }
    Material par;par.eps=run_eps;bool exit=q[2]<=0;
    Eval a=evaluate(F,M{},q,v,Z,heat,par,exit,run_speed,run_radius,0);
    Metric g=metric(q,exit,run_speed,run_radius,0,run_eps);
    V normal={{F(2,0),0,F(2,2)}};double norm=sqrt(dot(normal,normal));
    normal=normal*(1/norm);double U=-v[2]/norm;
    M root{};V lam;M axes;eigensystem(a.C,lam,axes);
    for(int j=0;j<3;j++){
        V dir={{axes(0,j),axes(1,j),axes(2,j)}};
        root=root+outer(dir,dir)*sqrt(lam[j]);
    }
    double J=a.J,Jz=sqrt(det(Z));
    M shear=ident()*par.mu+inv(Z)*(par.muv*Jz);
    double k=.5*((par.mu+par.muv/Jz)*J-trace(shear*a.C)/J);
    M sigma=root*shear*root*(1/(J*J))+ident()*(k/J);
    eigensystem(sigma,lam,axes);sort3(lam);
    V traction=a.P*normal;
    r[0]=v[0];r[1]=v[2];r[2]=(v[2]+g.beta[2])/g.N;
    r[3]=lam[0];r[4]=lam[2];r[5]=U;
    r[6]=traction[0]-U*a.momentum[0];
    r[7]=dot(v,traction)-U*(dot(v,a.momentum)-a.lagrangian);
}
