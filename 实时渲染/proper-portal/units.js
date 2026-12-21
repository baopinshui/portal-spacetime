/* Public seconds/metres; the proven atlas retains (ct,x) and beta internally.
 * GPU time is rebased independently from the high precision CPU history. */
(function(root){'use strict';
const norm=v=>Math.hypot(...v),clone=v=>JSON.parse(JSON.stringify(v));
function valid(c){if(!(Number.isFinite(c)&&c>0&&c<=1e12))throw Error('光速须为大于零、至多 10¹² 的有限数值');return c;}
function changeBeta(v,oldC,newC){const b=norm(v);if(!b)return v.slice();if(!(b<1))throw Error('速度必须小于光速');const next=Math.tanh(Math.atanh(b)*oldC/newC);if(next>=Math.sqrt(1-1e-8))throw Error('此光速会使现有快度超过 γ=10000 的数值范围');return v.map(x=>x*next/b);}
function frame(U,E,oldC,newC){const u=norm(U.slice(1)),eta=Math.asinh(u)*oldC/newC;if(eta>Math.acosh(1e4))throw Error('此光速会使相机超过 γ=10000 的数值范围');const rest=E.map(e=>e.slice(1).map((x,j)=>x-U[j+1]*e[0]/(U[0]+1))),us=U.slice(1).map(x=>u?x*Math.sinh(eta)/u:0),g=Math.hypot(1,...us);return {U:[g,...us],E:rest.map(e=>{const d=e.reduce((s,x,i)=>s+x*us[i],0);return [d,...e.map((x,i)=>x+us[i]*d/(g+1))];})};}
function motion(m,r){if(!m)return m;const n=clone(m);if(n.reference!==undefined)n.reference*=r;if(n.step!==undefined)n.step*=r;if(n.harmonic){n.harmonic.tau*=r;n.harmonic.period*=r;}for(const k of n.keys||[]){k.tau*=r;if(k.a)k.a=k.a.map(x=>x/(r*r));if(k.omega)k.omega=k.omega.map(x=>x/r);}return n;}
function circularMotion(m,tr,oldC,newC){if(!m||m.harmonic||m.mode!=='loop'||!tr?.active||norm(tr.drift)*oldC>1e-6)return null;const first=m.keys[0],a=first.a||[0,0,0],w=first.omega||[0,0,0],an=norm(a),wn=norm(w);if(!(an>0&&wn>an)||Math.abs(a.reduce((s,x,i)=>s+x*w[i],0))>1e-8*an*wn||m.keys.some(k=>norm((k.a||[0,0,0]).map((x,i)=>x-a[i]))>1e-10*an||norm((k.omega||[0,0,0]).map((x,i)=>x-w[i]))>1e-10*wn))return null;const radius=an/(wn*wn-an*an),beta=Math.tanh(oldC*Math.atanh(an/wn)/newC),gamma=1/Math.sqrt(1-beta*beta),period=2*Math.PI*radius/(gamma*beta),oldPeriod=m.keys.at(-1).tau-first.tau,start=first.tau*newC/oldC,out=motion(m,newC/oldC);out.keys=m.keys.map(k=>({tau:start+(k.tau-first.tau)*period/oldPeriod,a:a.map(x=>x/an*gamma*gamma*beta*beta/radius),omega:w.map(x=>x/wn*gamma*gamma*beta/radius)}));return out;}
function rescale(scene,newC,geometry){valid(newC);const s=clone(scene),oldC=scene.settings?.lightSpeed||1,r=newC/oldC,T=scene.camera.coordinateTime,newT=T*r;s.settings.lightSpeed=newC;
 s.mouths=s.mouths.map((m,i)=>{const tr=geometry?.proper?.tracks[i];let pos,B,vel,tau;
  if(tr?.active){const z=tr.centerAt(T);pos=z.z.slice(1);vel=z.F[0].slice(1).map(x=>x/z.F[0][0]);B=z.F.slice(1).map(e=>root.PortalMotion.inverseBoost(e,vel).slice(1));tau=z.tau;}
  else{vel=m.velocity||[0,0,0];pos=m.center.map((x,j)=>x+vel[j]*T);B=m.basis;tau=(m.clock||0)+T*Math.sqrt(1-vel.reduce((s,x)=>s+x*x,0));}
  vel=changeBeta(vel,oldC,newC);const gamma=1/Math.sqrt(1-vel.reduce((s,x)=>s+x*x,0)),out={...m,center:pos.map((x,j)=>x-vel[j]*newT),basis:B,velocity:vel,clock:tau*r-newT/gamma,unitC:newC,motion:circularMotion(m.motion,tr,oldC,newC)||motion(m.motion,r)};if(out.motion)out.motion.reference=tau*r;return out;
 });
 s.objects=s.objects.map(o=>{const oldV=o.velocity||[0,0,0],v=changeBeta(oldV,oldC,newC),elapsed=T-(o.time||0),oldInvGamma=Math.sqrt(1-oldV.reduce((s,x)=>s+x*x,0)),newInvGamma=Math.sqrt(1-v.reduce((s,x)=>s+x*x,0));return {...o,position:(o.position||[0,0,0]).map((x,j)=>x+oldV[j]*elapsed-v[j]*elapsed*r),velocity:v,time:(o.time||0)*r,proper:(o.proper||0)*r+elapsed*r*(oldInvGamma-newInvGamma),motion:motion(o.motion,r)};});
 Object.assign(s.camera,frame(s.camera.U,s.camera.E,oldC,newC));s.camera.coordinateTime*=r;s.camera.properTime*=r;s.units='metres; internal ct and beta; public controls in seconds';return s;
}
// A proper second advances c units of affine length. Keep the camera's UI
// acceleration in m/s² and integrate the small dimensionless boost a dt / c.
const C=root.RelativisticCamera?.prototype||root.PortalCamera?.prototype;
if(C){const original=C.update;C.update=function(dt,input={}){const c=this.geometry?.mouths?.[0]?.unitC||1;if(c===1)return original.call(this,dt,input);if(this.frozen||!(dt>0))return this;dt=Math.min(dt,.12);let thrust=(input.thrust||[0,0,0]).slice(),n=norm(thrust);if(n>1){thrust=thrust.map(x=>x/n);n=1;}if(input.roll)this.look(0,0,input.roll*dt);
 if(this.mode==='static'){const sp=[0,1,2].map(j=>thrust.reduce((s,x,i)=>s+x*this.E[i][j+1],0)),k=[1,...sp.map(x=>x*this.speed/c)],r=this.geometry.advance4(this.state,this.coordinateTime,k,c*dt,[this.U,...this.E]);this._accept4(r);if(r.vectors?.length===4){this.U=r.vectors[0];this.E=r.vectors.slice(1);}this.properTime+=r.travelled;this.stop();}
 else{const count=Math.max(1,Math.ceil(dt/.02)),h=dt/count,dir=n?thrust.map(x=>x/n):[0,0,0];for(let j=0;j<count&&!this.frozen;j++){const eta=.5*this.acceleration*n*h/c;if(eta)this._boost(dir,eta);const travelled=this._drift(c*h);this.properTime+=travelled;if(eta&&!this.frozen)this._boost(dir,eta*travelled/(c*h));this.orthonormalize();}}
 return this.orthonormalize();};}
root.PortalUnits={valid,changeBeta,frame,motion,rescale};
})(globalThis);
