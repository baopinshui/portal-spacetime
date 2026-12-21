uniform vec4 uReturnRegion[16];
// At the end of one straight face chord let x be its transverse endpoint,
// p the transverse slope and Q the orthogonal gluing. The map to the
// following endpoint is x' = b + k Q x + (gap + 2L) Q p. The intermediate
// chords are inside the aperture by convexity. Hence a strict invariant
// disk, free of emitters, proves an infinite past itinerary in one test.
bool emptyReturn(int m,int chart,vec3 q,vec3 v){
 vec4 data=uReturnRegion[m];
 if(chart==3||data.w==0.||((chart==1)!=(data.w>0.)))return false;
 float vz=abs(v.z),t=length(v.xy);
 if(vz<=t*.95)return false; // side and letter markers lie outside the tube
 float k=uScaleMap[m^1].x*uScaleMap[m].y;
 float R=abs(data.w)*(1.-4.e-6),freeRadius=R*(1.-k);
 vec2 p=v.xy/vz;
 float offset=length(data.xy),l=PI*uParams.z;
 if(offset>=freeRadius||length(q.xy)>=R||length(q.xy+l*p)>=R)return false;
 if(data.z<0.)return length(data.xy+(l-data.z)*p)<freeRadius;
 return offset+(l+data.z)*length(p)<freeRadius;
}
