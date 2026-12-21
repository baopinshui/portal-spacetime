const fs=require("fs")
process.chdir(__dirname)
eval(fs.readFileSync('../src/scene.js','utf8')+'\n'+fs.readFileSync('camera.js','utf8')+'\n'+main.toString()+';main()')
function main(){
 let all=1e5, grow=1e5, full=1e5, peak=0, crossings=[],last,clear=[100,100],where=[];
 for(let j=0;j<2040;j++){
  const t=j/60-10, {q:[r,_,z]}=position(t),x=(t-9)/2;
  const b=t<9?.6*t:t>=11?6:5.4+1.2*x*(1+x**3*(-2.5+x*(3-x)))
  const radius=t<11?rad(t):t>=17?2:1.5-.5*Math.cos(Math.PI*(t-11)/6)
  let m=t==0?.6:z/b
  if(m<0||m>1)throw Error('axial position '+j)
  const separation=r-((1-m)*2+m*radius);
  if(separation<=0) throw Error('frustum intrusion at '+j);
  if(t==0 && !(r>radius&&r<2))throw Error('annulus');
  all=Math.min(all,separation);if(t>=11)grow=Math.min(grow,separation);
  if(t>=11&&t<=17)full=Math.min(full,separation);
  if(last){
    peak=Math.max(peak,Math.hypot(z-last.z,r-last.r)*60);
    if(t>0&&Math.floor(Math.log2(r))!==Math.floor(Math.log2(last.r)))crossings.push([j,t,r,z])
  }
  if(t>=11){
    for(const c of [1.5,299792458]){
      // Check the two opposing projected limbs at their individual emission events.
      function limb(n){
        const g=Math.cosh(n*Math.atanh(.6/c)),v=n*.6,f=2**(-n)
        let lo=0,hi=60,phi;
        for(let i=0;i<45;i++){
          const u=(lo+hi)/2,h=(u-9)/2;
          const D=u<9?.6*u:u>=11?6:5.4+1.2*h*(1+h**3*(-2.5+h*(3-h)))
          const R=u<=11?1:u>=17?2:1.5-.5*Math.cos(Math.PI*(u-11)/6)
          const dx=r+(n?1:-1)*f*R,dz=f*g*(D+v*u)-z
          phi=Math.atan2(dx,dz)
          if(f*g*(u+v*D/(c*c))+Math.hypot(dx,dz)/c>t)hi=u;else lo=u
        }
        return phi
      }
      const gap=(limb(0)-limb(1))*180/Math.PI,i=c>10?1:0;
      if(gap<clear[i]){clear[i]=gap;where[i]=t}
    }
  }
  last={r,z}
 }
 console.log({all,grow,full,crossings,peak,clear,where})
}
