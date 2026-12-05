// RGB master curve fitted in display space, with fixed black and white points.
vec3 displayCurve(vec3 x){
  vec3 rgb = x + x*(1.-x)*(.425 + x*(.441 - .510*x));
  float luma = dot(rgb, vec3(.2126, .7152, .0722));
  return clamp(mix(vec3(luma), rgb, 1.10), 0., 1.);
}
