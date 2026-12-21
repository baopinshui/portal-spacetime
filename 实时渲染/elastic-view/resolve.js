// The transfer grid carries geometry only. Exact external material worldtube
// intersections run at full resolution. A transfer whose proper-time interval
// could meet any interior material falls back to the complete ray integrator.
function elasticResolve(source){let s=source.replace('#version 300 es','#version 300 es\n#define ES_EXTERNAL_ONLY');
 s=s.replace('void main(){',`uniform highp sampler2DArray uTransferSolid;
 bool esBeamClear(ivec2 cell,float first,float last){vec3 lo=vec3(FAR),hi=vec3(-FAR),clo=vec3(FAR),chi=vec3(-FAR);int empty=0;for(int i=0;i<4;i++){vec4 b=transferFetch(uTransferSolid,cell+ivec2(i%2,i/2));if(b.w>FAR*.25)return false;if(b.w<0.){empty++;continue;}lo=min(lo,b.xyz-vec3(b.w));hi=max(hi,b.xyz+vec3(b.w));clo=min(clo,b.xyz);chi=max(chi,b.xyz);}if(empty==4)return true;if(empty!=0||uRayMix!=0.)return false;float pad=2.*length(chi-clo)+.02*uParams.x;vec4 low=vec4(lo-vec3(pad),min(first,last)-2.e-4),high=vec4(hi+vec3(pad),max(first,last)+2.e-4);int node=0;for(int visit=0;visit<uSolidLoops;visit++){if(node>=uSolidFineSize.x)return true;int ref=2*uSolidFineSize.x+node;vec4 a=esTex(uSolidFine,3*ref),b=esTex(uSolidFine,3*ref+1),meta=esTex(uSolidFine,3*ref+2);if(any(greaterThan(a,b))||any(greaterThan(a,high))||any(lessThan(b,low))){node=int(meta.z+.5);continue;}if(meta.x<0.)return false;node++;}return false;}
 void main(){`);
 s=s.replace('for(int phase=0;phase<=uTransferHops;phase++){','int phase=0;for(int layer=0;layer<uTransferHops+9;layer++){');
 s=s.replace('rayPair=0;hit=scene4','solidDirect=phase==0;solidLODFootprint=solidDirect&&dot(uCamU.yzw,uCamU.yzw)<1.e-18?.3*uTanHalfFov/uResolution.x:0.;solidLODDistance=pathLength;rayPair=0;hit=scene4');
 s=s.replace('if(mouth>=hit||mouth>FAR*.5){done=true;break;}',`if(mouth>=hit||mouth>FAR*.5){if(solidNearest&&solidOpacity<.9999){vec3 color;float energy;esShade(K,rayScale,color,energy);if(uRadiometry>0.&&!esDataColor()){vec3 original=color;float D=1./max(energy,1.e-8);if(uColorShift)color=shiftRGB(color,D);if(uDoppler)color*=clamp(D*D*D,uBrightnessRange.x,uBrightnessRange.y);color=mix(original,color,uRadiometry);}solidAccum+=solidTransmission*solidOpacity*color;solidTransmission*=1.-solidOpacity;float advance=hit+3.e-5;X+=K*advance;pathLength+=advance;continue;}done=true;break;}`);
 s=s.replace('float rho=length(local.yz)',`PM entryFrame;vec4 entryLocal=pmLocate(index,X+K*mouth,entryFrame);float startTau=entryLocal.x*uInvC+uEpochSeconds,endTau=local.x*uInvC+uEpochSeconds;if(!esBeamClear(cell,startTau,endTau))discard;float rho=length(local.yz)`);
 s=s.replace('transferred=true;','transferred=true;phase++;');
 s=s.replace('col=vec3(1.)-exp(', 'col=solidAccum+solidTransmission*col;col=vec3(1.)-exp(');return s;
}
