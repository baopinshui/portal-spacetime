 const finalView=FIT_CAMERA;
 const shotUniform=name=>gl.getUniformLocation(program,name);
 const setArt=async(name,slot,b64)=>{
    const im=new Image();
    im.src='data:image/png;base64,'+b64;await im.decode();
    gl.activeTexture(gl.TEXTURE0+slot);gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,im);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
    gl.generateMipmap(gl.TEXTURE_2D);gl.uniform1i(shotUniform(name),slot);
    return [im.width,im.height];
 };
 await setArt('sheetArt',11,'ASSET_INK');
 gl.activeTexture(gl.TEXTURE0);
 const endPhi=199.7*Math.PI/180;
 const endPos=rot([7.03,0,2.52],endPhi);
 const sheet=placed.world([.65,1,.055]);
 const YF=40*Math.PI/180;
 const z0=placed.unit*540/Math.tan(.5*YF)/138;
 const ref=add(sheet,[0,0,z0]);
 const mid1=add(placed.world([.65,-4,.055]),[0,0,z0+.95]);
 const mid2=add(placed.world([18.9,-13.3,.055]),[0,0,z0-.04]);
 const U=Object.fromEntries(['light','pullTime','viewJitter'].map(k=>[k,shotUniform(k)]));
 function camera(k){
    const u=ease(k/85),l=1-u;
    const eye=add(linear(ref,mid1,l*l*l,3*l*l*u),linear(mid2,endPos,3*l*u*u,u*u*u));
    const [yaw,pitch,roll]=finalView;
    const az=deskBearing+(TAU+yaw-deskBearing)*ease((k-4)/81);
    const el=-Math.PI/2+(pitch+Math.PI/2)*ease(k/83);
    const r=rot([0,-1,0],az),f=rot([Math.cos(el),0,Math.sin(el)],az),v=cross(r,f);
    const c=Math.cos(roll*u),s=Math.sin(roll*u);
    const basis=[...linear(r,v,c,s),...linear(v,r,c,-s),...f];
    const F0=360/Math.PI*Math.atan(Math.tan(.5*YF)*16/9);
    const hfov=F0+(123-F0)*ease(k/82);
    return {basis,eye,hfov};
 }
 const locked=181;
 const secant=.228,slow=.00715,transition=6;
 // Integrate a cubic velocity ramp exactly; time dilation applies to clocks too.
 function excess(x){
   if(x<=0)return 0;
   const u=x/transition;
   return u>=1?x-.5*transition:transition*u*u*u*(1-.5*u);
 }
 function orbitAngle(k){
    const t=locked-k,a=excess(t),b=excess(locked-86);
    return slow*t+(secant-slow)*a+(TAU*12-slow*(locked-86)-(secant-slow)*b)*(a/b)**4;
 }
 window.chapter=(k,w=960,ss=1,style={})=>{
    const {R=6.19,Z=3.77,width=1.675,height=2.92,lead=.514,depth=.247,dim=.265}=style;
    const view=camera(k);
    const u=excess(locked-k),time=40+locked/60-((1-slow/secant)*u+(locked-k)*slow/secant)/60;
    gl.uniform2f(U.viewJitter,style.jx||0,style.jy||0);
    gl.uniform1f(U.pullTime,ease(k/55));
    gl.uniform1f(U.light,1-dim*ease((k-135)/43));
    pose=null;
    if(k>=86){
       const at=t=>{
         const a=orbitAngle(t),size=Math.exp(-K*a);
         return {orbit:[endPhi-Math.PI+lead+a,R,Z],extent:[width*size,height*size,depth*size]};
       };
       const samples=k>=110&&k<=179?style.spin:0;
       pose=samples?{ss,samples:Array.from({length:samples},(_,i)=>at(k+((i+.5)/samples-.5)*.34))}:at(k);
    }
    return WeylRoom.frame(Math.round(k),w,{...view,time,c:299792458,ss,shift:false}).canvas;
 };
