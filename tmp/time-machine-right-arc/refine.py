from pathlib import Path
p=Path('tmp/time-machine-right-arc/shot.js');s=p.read_text()
i=s.index(' const behind=[0,.41,-2.55],duration=8;');j=s.index(' function bezier(',i)
s=s[:i]+''' const behind=[0,.41,-2.55],bend=2.8,duration=12.8;
 const upper=[-2.39,2.52,-.04],vu=[-.21,-.10,-.27],au=[.11,-.022,-.04];
 function quintic(a,b,va,vb,aa,ab,span){
   const h=span/5,h2=span*span/20;
   const pts=[a,add(a,mul(va,h)),add(add(a,mul(va,2*h)),mul(aa,h2)),
              add(sub(b,mul(vb,2*h)),mul(ab,h2)),sub(b,mul(vb,h)),b];
   return [pts,pts.slice(1).map((v,i)=>mul(sub(v,pts[i]),1/h))];
 }
 const firstLeg=quintic(lp,upper,camV,vu,zero,au,bend);
 const backLeg=quintic(upper,behind,vu,zero,zero,zero,duration-bend);
 // Join the acceleration as well as the tangent, and park without a speed discontinuity.
 backLeg[0][2]=add(backLeg[0][2],mul(au,(duration-bend)**2/20));
 backLeg[1]=backLeg[0].slice(1).map((v,i)=>mul(sub(v,backLeg[0][i]),5/(duration-bend)));
'''+s[j:]
i=s.index('   if(k<43)');j=s.index('\n }',i)
s=s[:i]+'''   if(k<44){const u=k/44,T=1.16;return u*u*(3-2*u)*T+44*(u*(1-u)**2*dt+u*u*(u-1)*.042);}
   return animation([[-33,-1.7],[44,1.16],[80,2.8],[168,7.0],[252,11.1],[304,12.8],[337,21],[375,48],[join,targetTime-t0]],k);
'''+s[j:]
s=s.replace('const eye=add(waiting,bezier(path,u)),speed=bezier(derivative,u);','const leg=elapsed<bend?firstLeg:backLeg,v=elapsed<bend?elapsed/bend:Math.min(1,(elapsed-bend)/(duration-bend));\n   const eye=add(waiting,bezier(leg[0],v)),speed=bezier(leg[1],v);')
s=s.replace('   const fov=animation([[0,85],[26,83],[90,54],[160,49],[218,61],[join,61]],k);','''   const axes=p.E.map(e=>PortalMotion.boost(e,mul(speed,-1)).slice(1)),xs=[],ys=[];
   for(const x of [-.54,.54]) for(const y of [-.54,.54]) for(const z of [-.54,.54]){
     const ray=restRay(add(waiting,[x,y,z]),eye,speed),depth=dot(ray,axes[2]);
     xs.push(dot(ray,axes[0])/depth);ys.push(dot(ray,axes[1])/depth);
   }
   const fill=Math.max((Math.max(...xs)-Math.min(...xs))/.96,(Math.max(...ys)-Math.min(...ys))/(.79*2*1080/1920));
   const framed=2*Math.atan(fill)*180/Math.PI;
   const fov=mix(mix(85,framed,ramp(k,0,87)),61,ramp(k,245,304));''')
s=s.replace(',dt,path};',',dt,upper,behind};');p.write_text(s,'utf8')
