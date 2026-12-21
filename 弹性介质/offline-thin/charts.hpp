// Exterior ADM data. Positive s is the circularly moving entrance.
Metric metric(V q,bool flat,double speed,double radius,double,double eps){
    Metric g{}; g.N=1;
    if(flat) return g;
    double scale=1/(radius*(1-eps*speed*speed));
    double a=-speed*speed*scale, w=-speed*scale;
    g.N=1+eps*a*q[0];
    g.nu=a*q[0]*(2+eps*a*q[0]);
    g.beta={{w*q[2],0,-w*q[0]}};
    g.gradN={{a,0,0}};
    g.db(0,2)=w; g.db(2,0)=-w;
    return g;
}
