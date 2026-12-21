#include "material.hpp"
using std::isfinite;
#define THIN_FN inline
#include "element.hpp"
struct State {vector<Node> node; vector<Point> point; State(int n,int p):node(n),point(p){}};
struct Body {
    int nv,ne; double eps,speed,radius;
    Material par; vector<Cell> cell; vector<Local> local;
    vector<vector<std::pair<int,int>>> adjacent;
    State state,stage,k; vector<double> energy,clearance;
    Body(int n,int e,const int* ids,const double* grad,const double* q,const double* v,
         double epsilon,double sp,double rad):nv(n),ne(e),eps(epsilon),speed(sp),radius(rad),
         cell(e),local(e),adjacent(n),state(n,4*e),stage(n,4*e),k(n,4*e),energy(e),clearance(e) {
        par.eps=eps;
        for(int j=0;j<n;j++) state.node[j]={vec(q+3*j),vec(v+3*j)};
        for(auto& p:state.point)p={ident(),0};
        for(int i=0;i<e;i++)for(int j=0;j<4;j++){
            int a=ids[4*i+j]; cell[i].id[j]=a; cell[i].grad[j]=vec(grad+12*i+3*j);
            adjacent[a].push_back({i,j});
        }
    }
    bool rhs(const State& y){
        int bad=0;
        #pragma omp parallel for reduction(+:bad) schedule(static)
        for(int e=0;e<ne;e++){
            const auto& t=cell[e];
            if(!element_rhs(t.id,t.grad,y.node.data(),&y.point[4*e],&k.point[4*e],
                            local[e],energy[e],clearance[e],par,speed,radius))bad++;
        }
        if(bad)return false;
        #pragma omp parallel for reduction(+:bad) schedule(static)
        for(int i=0;i<nv;i++){
            M mass{};V force{};
            for(auto p:adjacent[i]){auto& el=local[p.first];mass=mass+el.mass[p.second];force=force+el.rhs[p.second];}
            if(!(mass(0,0)>0 && mass(0,0)*mass(1,1)>mass(0,1)*mass(1,0) && det(mass)>0)){bad++;continue;}
            k.node[i]={y.node[i].v,inv(mass)*force};
        }
        return !bad;
    }
    void advance(State& to,const State& from,double alpha,double dt){
        #pragma omp parallel for schedule(static)
        for(int i=0;i<nv;i++){
            auto a=state.node[i],b=from.node[i],d=k.node[i];
            to.node[i]={a.q+(b.q-a.q+d.q*dt)*alpha,a.v+(b.v-a.v+d.v*dt)*alpha};
        }
        #pragma omp parallel for schedule(static)
        for(int i=0;i<4*ne;i++){
            auto a=state.point[i],b=from.point[i],d=k.point[i];
            to.point[i]={a.Z+(b.Z-a.Z+d.Z*dt)*alpha,a.heat+(b.heat-a.heat+d.heat*dt)*alpha};
        }
    }
    bool step(double dt){
        if(!rhs(state))return false;advance(stage,state,1,dt);
        if(!rhs(stage))return false;advance(stage,stage,.25,dt);
        if(!rhs(stage))return false;advance(state,stage,2./3,dt);return true;
    }
};
#define API extern "C" __declspec(dllexport)
API void* create(int n,int e,const int* ids,const double* grad,const double* q,const double* v,double eps,double speed,double radius,int threads){
    omp_set_num_threads(threads);return new Body(n,e,ids,grad,q,v,eps,speed,radius);
}
API void destroy(Body* b){delete b;}
API int steps(Body* b,double dt,int count){int i=0;for(;i<count && b->step(dt);i++);return i;}
API void snapshot(Body* b,double* qv,double* internal){
    static_assert(sizeof(Node)==6*sizeof(double) && sizeof(Point)==10*sizeof(double));
    std::memcpy(qv,b->state.node.data(),sizeof(Node)*b->nv);
    std::memcpy(internal,b->state.point.data(),sizeof(Point)*4*b->ne);
}
API void restore_internal(Body* b,const double* internal){
    std::memcpy(b->state.point.data(),internal,sizeof(Point)*4*b->ne);
}
API int diagnose(Body* b,double* info){
    if(!b->rhs(b->state))return 0;
    double sum=0;for(double e:b->energy)sum+=e;
    info[0]=sum/b->ne;info[1]=*std::min_element(b->clearance.begin(),b->clearance.end());return 1;
}
API void clipping(const double* s,double* out){auto f=fraction(s);out[0]=f.val;for(int i=0;i<4;i++)out[i+1]=f.d[i];}
