function windAngles(t){
  // Integral of a cubic velocity ease. End speeds and acceleration join continuously.
  function ramp(x,d){
    if(x<=0)return 0;
    if(x>=d)return x-d*.5;
    const u=x/d;return d*u*u*u*(1.-.5*u);
  }
  const omega=.90,b=omega*ramp(t-.45,1.75);
  return {a:b-omega*ramp(t-14.75,1.60),b};
}
