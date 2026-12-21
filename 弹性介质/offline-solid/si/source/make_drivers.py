import pathlib
HERE=pathlib.Path(__file__).resolve().parent;parent=HERE.parent
s=(parent/'solid.py').read_text()
s=s.replace("HERE/'solid.dll'","HERE/'solid_si2.dll'")
s=s.replace("metric_native=bind('solid_metric',[P,P],None)","setlight=bind('solid_light_speed',[V,C.c_double],None)")
s=s.replace("eval_native=bind('solid_eval',[P,P],None)","eval_native=bind('solid_eval_si',[P,P,C.c_double],None)")
s=s.replace("eval_causal=bind('solid_eval_causal',[P,P],None)","C_SI=299792458.0")
a=s.index('def native_metric');b=s.index('class Solid:')
s=s[:a]+'''def native_eval(x,c=C_SI):
    x=np.array(x,dtype='d');out=np.empty(38);eval_native(x.ctypes.data_as(P),out.ctypes.data_as(P),1/c**2 if c else 0.);return out
'''+s[b:]
s=s.replace("DEFAULT=dict(mu=.12,lam=.12,muv=.08,relax=.4)","DEFAULT=dict(mu=.18,lam=0.,muv=.10,relax=.4)")
s=s.replace("law='lognh'):","law='causal',c=C_SI):").replace('self.n=n;self.nv=', 'self.c=c;self.eps=1/c**2 if c else 0.;self.n=n;self.nv=')
s=s.replace('geometry(self.h,radius,spin,body_speed);init(self.h,t,mode)','geometry(self.h,radius,spin,body_speed);setlight(self.h,c);init(self.h,t,mode)')
s=s.replace('def rotation_stats(q,v,weights,E,P,center,L):','def rotation_stats(q,v,weights,E,P,center,L,eps=1/C_SI**2):')
s=s.replace('g=1/np.sqrt(1-v2);b=(g-1)/v2 if v2>1e-20 else .5','g=1/np.sqrt(1-eps*v2);b=eps*g*g/(g+1)')
s=s.replace('rest_center_shift=-np.cross(Vc,Lrest)/(E/g)','rest_center_shift=-eps*np.cross(Vc,Lrest)/(E/g)')
s=s.replace('(g*(1-v@Vc))','(g*(1-eps*(v@Vc)))')
s=s.replace("totalE=float(e.sum());totalP=p.sum(0);center=np.einsum('i,ij->j',e,s.q)/totalE", "excessE=float(e.sum());totalE=float(s.weights.sum()+s.eps*excessE);totalP=p.sum(0);center=np.einsum('i,ij->j',s.weights+s.eps*e,s.q)/totalE")
s=s.replace('energy=totalE,momentum=', 'energy=excessE,energy_mass_equivalent=totalE,momentum=')
s=s.replace("out['angular_momentum']))","out['angular_momentum'],s.eps))")
s=s.replace("dust=1+s.heat.ravel()-2*(s.params['mu']+s.params['muv'])","dust=1+s.eps*(s.heat.ravel()-2*(s.params['mu']+s.params['muv']))")
s=s.replace('kmax/(dust+kmax)','kmax/(dust+s.eps*kmax)').replace('(dust+kmin).min()','(dust+s.eps*kmin).min()')
s=s.replace('        self.c=c;', "        if law!='causal':raise ValueError('This SI solver implements the causal constitutive model only.')\n        self.c=c;")
(HERE/'solid.py').write_text(s)

s=(parent/'gpu.py').read_text()
s=s.replace("code=s+r'''", "s=s.replace('constexpr double EPS=1.0/(299792458.0*299792458.0);','constexpr double EPS='+format(solid.eps if solid is not None else 1/C_SI**2,'.17e')+';')\n    code=s+r'''")
s=s.replace('r.speed2<.995','EPS*r.speed2<.995')
s=s.replace('mass[9*qi+i]=r.mass.x[i];','if(EPS!=0)mass[9*qi+i]=r.mass.x[i];').replace('Msum=Msum+mat(mass+9*qi);','Msum=Msum+(EPS==0?ident():mat(mass+9*qi));')
a=s.index(' Metric g=metric(q,false,speed,radius,spin);');b=s.index('\n}',a)
s=s[:a]+''' Eval r=evaluate(F,M{},q,v,Z,heat,matpar,false,speed,radius,spin);
 for(int i=0;i<3;i++)pe[4*qi+i]=r.momentum[i];pe[4*qi+3]=dot(r.momentum,v)-r.lagrangian;
 Metric g=metric(q,false,speed,radius,spin,matpar.eps);V z=v+g.beta;double l=r.properRate;
 M G0=(F*tr(F))*matpar.mu+(F*inv(Z)*tr(F))*(matpar.muv*sqrt(det(Z)));
 M Hr=ident()+outer(z,z)*(matpar.eps/(l*(g.N+l))),Gr=Hr*G0*Hr;V ge=eigenvalues(Gr),stretches=eigenvalues(r.C);
 double kmax=(ge[1]+ge[2])/r.J,kmin=(ge[0]+ge[1])/r.J,dust=1+matpar.eps*(heat-2*(matpar.mu+matpar.muv));
 scalars[6*qi]=r.J;scalars[6*qi+1]=r.speed2;scalars[6*qi+2]=sqrt(fmax(0.,stretches[0]));scalars[6*qi+3]=sqrt(fmax(0.,stretches[2]));scalars[6*qi+4]=kmax/(dust+matpar.eps*kmax);scalars[6*qi+5]=dust+matpar.eps*kmin;
'''+s[b:]
(HERE/'gpu.py').write_text(s)

s=(parent/'run.py').read_text().replace("default=.12","default=.18",1).replace("default=.12","default=0.",1).replace('default=.08','default=.10').replace("default='lognh'","default='causal'")
s=s.replace("args=ap.parse_args();", "ap.add_argument('--light-speed',type=float,default=C_SI);ap.add_argument('--density',type=float,default=1000.);ap.add_argument('--newtonian',action='store_true')\n    args=ap.parse_args();")
s=s.replace("schema='portal-solid-1'","schema='portal-solid-si-1'")
s=s.replace("config['law']=args.law;","config['c_m_s']=args.light_speed;config['solver_c']=0. if args.newtonian else args.light_speed;config['approximation']='analytic Newtonian limit, checked against cancellation-free finite-c solver' if args.newtonian else 'full finite-c equations';config['density_kg_m3']=args.density;config['units']=dict(length='m',time='s',velocity='m/s',specific_energy='J/kg',moduli='Pa divided by reference density');config['law']=args.law;")
s=s.replace('1/np.sqrt(1-args.speed**2)','1/np.sqrt(1-(args.speed/args.light_speed)**2) if args.light_speed else 1')
s=s.replace('args.speed>=args.radius/(args.radius+2.3)','args.light_speed and args.speed>=args.light_speed*args.radius/(args.radius+2.3)').replace('args.spin*2.3>=1','args.light_speed and args.spin*2.3>=args.light_speed')
s=s.replace('body_speed=args.body_speed,law=args.law)','body_speed=args.body_speed,law=args.law,c=config[\'solver_c\'])')
s=s.replace("row['energy_relative_error']=row['energy']/E0-1", "row['energy_relative_error']=(row['energy']-E0)/max(abs(E0),float(s.weights.sum())*args.speed**2,1e-8)")
s=s.replace("row['sound_speed_upper_bound']>=1","args.light_speed and row['sound_speed_upper_bound']>=args.light_speed")
s=s.replace("ap.add_argument('--newtonian',action='store_true')", "ap.add_argument('--newtonian',action=argparse.BooleanOptionalAction,default=None)")
s=s.replace("args=ap.parse_args();dest=", "args=ap.parse_args()\n    if args.newtonian is None:\n        args.newtonian=(args.light_speed==C_SI and max(abs(args.speed),abs(args.body_speed),abs(args.spin)*2.3,np.sqrt(2*(args.mu+args.muv)))<1.)\n    dest=")
(HERE/'run.py').write_text(s)
