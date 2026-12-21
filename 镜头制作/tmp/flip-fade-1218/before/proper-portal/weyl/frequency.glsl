// D = nu_observer / nu_emitter. A backward ray carries E=1/D.
// Store reciprocal thresholds on the host so both sides agree at the boundary.
uniform vec4 uFrequency; // display, 1/display, cutoff (0 disables it), 1/cutoff
uniform vec2 uFrequencyLog; // 1/log2(display), 1/log2(cutoff/display)
uniform vec2 uTraceRange;
float frequencyFade(float E){
 if(uRayMix==0.&&uTraceRange.x>0.&&(E>=uTraceRange.x||E<=uTraceRange.y))return 1.;
 if(uFrequency.z<=0.||uRayMix!=0.||(E<=uFrequency.x&&E>=uFrequency.y))return 0.;
 if(E>=uFrequency.z||E<=uFrequency.w)return 1.;
 return clamp(log2((E>1.?E:1./E)*uFrequency.y)*uFrequencyLog.y,0.,1.);
}
