// In the drawing the horizontal axis is -z, the vertical is -x.
const drift=.2, Q=1/3;
function phase(x) {return x<=0?0:x>=1?1:x*x*x*(10+x*(-15+6*x))}
function radius(t){
 const u=(Math.abs(t)-5)/8;
 return u<=0?2*Q:u>=1?2:1+Q-(1-Q)*Math.cos(Math.PI*u);
}
function centreB(t){
 const x=(Math.abs(t)-13)/2;
 if(x<=0)return drift*t;
 return Math.sign(t)*(x>=1?2.8:2.6+.4*x*(1+x**3*(-2.5+x*(3-x))));
}
// The nearest right-hand image recedes at 0.2 m/s in the developed
// chart. Ease into a steady retreat and leave its near edge in shot.
function retreat(t){
 const u=t-84;
 if(u<=0)return 0;
 const ramp=x=>x<0?0:x>=1?x-.5:x**4*(2.5+x*(-3+x));
 return 10.46*phase(u/26)+.15*(26*ramp(u/26)-14*ramp((u-186)/14));
}
function position(t){
 const r=1.47+2.45*phase(Math.abs(t)/15)+retreat(t);
 return {q:[r,0,.5*centreB(t)],forward:[-1,0,0]};
}
function cameraAt(t,c){
 const p=position(t);
 return {mode:'static',state:{chart:0,q:p.q,ruler:1},coordinateTime:t*c,forward:p.forward,up:[0,1,0],properTime:t+16,speed:1}
}
function flight(c){
 const I=[[1,0,0],[0,1,0],[0,0,1]],flip=[[-1,0,0],[0,1,0],[0,0,-1]];
 const s=Math.sqrt(c*c-drift*drift);
 const mouths=[{center:[0,0,0],clock:0,velocity:[0,0,0],unitC:c,basis:I,weylScale:1},
 {center:[0,0,0],clock:0,unitC:c,velocity:[0,0,drift/c],basis:flip,weylScale:(1+Q)/2,pulse:{period:16*s/c,amplitude:(1-Q)/(1+Q),phase:90}}];
 const settings={lightSpeed:c,rayMix:0,transferEnabled:false,fov:106,colorShift:true,doppler:true,shiftDisplayLimit:2,shiftBWLimit:64,shiftTraceEnabled:false,shiftTraceLimit:4096,shiftCutoff:true,brightnessMin:.5,brightnessMax:2,timeScale:1,budget:2048,debug:0};
 const obj=(id,type,position,r,color)=>({id,name:id,type,chart:0,pair:0,position,size:[r,r,r],angles:[0,0,0],velocity:[0,0,0],color,style:1,time:0,proper:0});
 return {params:{R:2,a:.048,h:.096/Math.PI},mouths,objects:[obj('floor','plane',[0,-2.75,0],1,[1,1,1]),
 obj('l','sphere',[-4,-1.75,5],1,[.98,.64,.28]),obj('r','sphere',[-4,-1.5,-4],1.25,[.49,.81,.98]),
 obj('ref','sphere',[-6,-1.5,.45],1.25,[.72,.56,.95])],camera:cameraAt(-16,c),settings}
}
