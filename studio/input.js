(function(root){
'use strict';
class Smoother {
  constructor(){this.reset();}
  reset(){this.keys=[0,0,0,0];this.mouse=[0,0];}
  pushMouse(x,y){this.mouse[0]+=x;this.mouse[1]+=y;}
  step(dt,target,keyTau,mouseTau){
    dt=Math.max(0,dt);
    const fraction=tau=>tau>0?-Math.expm1(-dt/tau):1;
    const k=fraction(keyTau),m=fraction(mouseTau);
    // Integrate the exponential over the frame, rather than applying its end
    // value for the whole frame. This preserves travel at different frame rates.
    const mean=keyTau>0?(dt>0?keyTau*k/dt:1):0;
    const input=target.map((v,i)=>{
      const old=this.keys[i];this.keys[i]=v+(old-v)*(1-k);
      return v+(old-v)*mean;
    });
    const mouse=this.mouse.map((v,i)=>{const applied=v*m;this.mouse[i]-=applied;return applied;});
    return {thrust:input.slice(0,3),roll:input[3],mouse};
  }
}
root.PortalInput={Smoother};
if(typeof module!=='undefined')module.exports=root.PortalInput;
})(typeof globalThis!=='undefined'?globalThis:window);
