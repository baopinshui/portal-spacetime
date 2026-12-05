// Exact reference-volume fraction of a linearly cut tetrahedron. Differentiate
// its prism decomposition without divisions between same-sign vertex values.
struct Dual { double val=0; double d[4]{}; };
THIN_FN Dual operator-(Dual a,Dual b){a.val-=b.val;for(int k=0;k<4;k++)a.d[k]-=b.d[k];return a;}
THIN_FN Dual operator+(Dual a,Dual b){a.val+=b.val;for(int k=0;k<4;k++)a.d[k]+=b.d[k];return a;}
THIN_FN Dual operator*(Dual a,Dual b){for(int k=0;k<4;k++)a.d[k]=a.d[k]*b.val+a.val*b.d[k];a.val*=b.val;return a;}
THIN_FN Dual operator/(Dual a,Dual b){a.val/=b.val;for(int k=0;k<4;k++)a.d[k]=(a.d[k]-a.val*b.d[k])/b.val;return a;}
THIN_FN Dual fraction(const double *s){
    Dual one{1}, x[4]; int pos[4],neg[4],np=0,nn=0;
    for(int i=0;i<4;i++){x[i].val=s[i];x[i].d[i]=1;if(s[i]>0)pos[np++]=i;else neg[nn++]=i;}
    if(!np)return Dual{};if(!nn)return one;
    auto edge=[&](int a,int b){return x[a]/(x[a]-x[b]);};
    if(np==1)return edge(pos[0],neg[0])*edge(pos[0],neg[1])*edge(pos[0],neg[2]);
    if(nn==1)return one-edge(neg[0],pos[0])*edge(neg[0],pos[1])*edge(neg[0],pos[2]);
    Dual ac=edge(pos[0],neg[0]),ad=edge(pos[0],neg[1]),bc=edge(pos[1],neg[0]),bd=edge(pos[1],neg[1]);
    return ac*ad+(one-ac)*ad*bc+(one-ad)*bc*bd;
}
struct Point {M Z; double heat;};
struct Node {V q,v;};
struct Cell {int id[4]; V grad[4];};
struct Local {V rhs[4]; M mass[4];};

THIN_FN Dual triangle_fraction(const double *s){
    int pos=0,last_pos=-1,last_neg=-1;
    Dual x[3];
    for(int j=0;j<3;j++){
        x[j].val=s[j];x[j].d[j]=1;
        if(s[j]>0){pos++;last_pos=j;}else last_neg=j;
    }
    if(pos==0)return Dual{};
    if(pos==3)return Dual{1};
    int a=pos==1?last_pos:last_neg,b=(a+1)%3,c=(a+2)%3;
    Dual corner=(x[a]/(x[a]-x[b]))*(x[a]/(x[a]-x[c]));
    return pos==1?corner:Dual{1}-corner;
}

template<int K=4>
THIN_FN bool element_rhs(const int* ids,const V* grad,const Node* nodes,const Point* points,
                         Point* rates,Local& out,double& energy,double& clearance,
                         Material par,double speed,double radius){
    int bad=0;
    const double eps=par.eps;
    out={};M F{},Fd{},sumP{};double s[4],fdot=0,dL=0;
    if constexpr(K==3)F(1,1)=1; // uniform out-of-plane extension, y=Y
    for(int j=0;j<K;j++){
        auto a=nodes[ids[j]];s[j]=a.q[2];F=F+outer(a.q,grad[j]);Fd=Fd+outer(a.v,grad[j]);
    }
    Dual f;
    if constexpr(K==3)f=triangle_fraction(s);else f=fraction(s);
    double w=f.val;
    // At a vertex or edge on the plane the one-sided cut volume can
    // vanish to first order only for a whole coplanar face.
    int positive=0;
    for(int j=0;j<K;j++)positive+=(s[j]>0);
    bool cut=positive>0 && positive<K;
    for(int j=0;j<K;j++)fdot+=f.d[j]*nodes[ids[j]].v[2];
    energy=0;clearance=2;
    if(!(det(F)<0))return false;
    if(cut){
        for(int i=0;i<K;i++)for(int j=i+1;j<K;j++)if((s[i]>0)!=(s[j]>0)){
            double u=s[i]/(s[i]-s[j]);V p=nodes[ids[i]].q*(1-u)+nodes[ids[j]].q*u;
            clearance=fmin(clearance,2-hypot(p[0],p[1]));
        }
        if(clearance<=0)return false;
    }
    for(int j=0;j<K;j++){
        auto a=nodes[ids[j]];auto m=points[j];
        if(!(m.Z(0,0)>0 && m.Z(0,0)*m.Z(1,1)>m.Z(0,1)*m.Z(1,0) && det(m.Z)>0)){
            bad++;continue;
        }
        if((cut||w>0) && !(metric(a.q,false,speed,radius,0,eps).N>0)){bad++;continue;}
        auto evaluateSide=[&](bool exit,const M* rate=nullptr,double heat=0){
            return evaluate(F,Fd,a.q,a.v,m.Z,m.heat,par,exit,speed,radius,0,rate,heat);
        };
        auto store=[&](const Eval& z,double weight){
            out.rhs[j]=out.rhs[j]+(z.metricForce-z.drift)*weight;
            out.mass[j]=out.mass[j]+z.mass*weight;
            sumP=sumP+z.P*weight;
            energy+=weight*(dot(z.momentum,a.v)-z.lagrangian)/K;
            if(!(eps*z.speed2<1 && z.properRate>0 && isfinite(z.lagrangian)))bad++;
        };
        if(!cut){
            auto z=evaluateSide(w==0);store(z,1);rates[j]={z.Zdot,z.heatdot};
        }else{
            auto plus=evaluateSide(false), minus=evaluateSide(true);
            dL+=plus.lagrangian-minus.lagrangian;
            out.rhs[j]=(minus.momentum-plus.momentum)*fdot;
            double zp=w/plus.J,zm=(1-w)/minus.J;
            M rate=(plus.Zdot*zp+minus.Zdot*zm)*(1/(zp+zm));
            M scaled=inv(m.Z)*rate;
            double heat=par.muv*par.relax*.5*sqrt(det(m.Z))*(zp+zm)
                *trace(scaled*scaled)/(w*plus.properRate+(1-w)*minus.properRate);
            store(evaluateSide(false,&rate,heat),w);store(evaluateSide(true,&rate,heat),1-w);
            rates[j]={rate,heat};
        }
    }
    for(int j=0;j<K;j++){
        out.rhs[j]=out.rhs[j]+sumP*grad[j];
        out.rhs[j][2]+=dL*f.d[j];
    }
    return !bad;
}
