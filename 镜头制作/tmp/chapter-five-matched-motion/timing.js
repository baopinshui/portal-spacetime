const firstFrame=74965, deskIn=76684-firstFrame, apart=77201-firstFrame, fieldIn=77518-firstFrame;
const ease=(x,a,b)=>{const u=Math.min(1,Math.max(0,(x-a)/(b-a)));return u**3*(10-15*u+6*u*u);};
const rate=9.736106962476475, railYaw=-.38, period=2*Math.PI*1.72/.30*1.78/2.22;
const rail=[Math.sin(railYaw),0,Math.cos(railYaw)];
const middleB=[6.65,-.12,-2.75],middleA=[-3.56,-.38,2.23];
function filmTime(k){
  const n=k+437,u=Math.min(1,Math.max(0,(k-530)/130));
  const area=130*(u**6-3*u**5+2.5*u**4)+Math.max(0,k-660);
  return 133.39900864035084+rate*(.085*n+.415*area)/60;
}
function railCenter(mid,t){
 const travel=-1.92*Math.cos(2*Math.PI*t/period);
 return mid.map((x,j)=>x+rail[j]*travel);
}
