 const metricLoc=shotUniform('newLine');
 const cut=265,settle=114;
 window.chapter=(k,w=960,ss=1,style={})=>{
   // k=0 is the editor's playhead. The last chapter frame is k=39.
   const elapsed=cut+10*(1-Math.exp(-k/10));
   const leg=85*(1-k/settle);
   const view=camera(leg);
   const time=40+(181+(elapsed-181)*.00715/.228)/60;
   gl.uniform2f(U.viewJitter,style.jx||0,style.jy||0);
   gl.uniform1f(U.pullTime,ease(leg/55));
   gl.uniform1f(U.light,.735);
   gl.uniform1f(metricLoc,ease((k-13)/31));
   const a=.00715*(181-elapsed),size=Math.exp(-K*a);
   pose={jx:style.jx||0,jy:style.jy||0,orbit:[endPhi-Math.PI+.514+a,6.19,3.77],extent:[1.675*size,2.92*size,.247*size]};
   return WeylRoom.frame(Math.round(elapsed),w,{...view,time,c:299792458,ss,shift:false}).canvas;
 };
