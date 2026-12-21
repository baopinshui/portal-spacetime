 for(int i=0;i<2;i++){
   vec3 c=center(i,time),p=ro-c;
   float station=clamp(dot(-p,rd),0.,best),angleHere=angle(i,time-station);
   vec3 local=ry(p,-angleHere),dir=ry(rd,-angleHere);
   vec3 dye=i==0?vec3(.97,.58,.065):vec3(.055,.68,.88);
   for(int side=-1;side<=1;side+=2){
     vec3 ball=vec3(float(side)*(R()+aa()+.44),0,0);
     float t=sphereHit(local,dir,ball,.14);
     if(t<best){vec3 n=ry(normalize(local+t*dir-ball),angleHere);color=shade(dye,n,rd,t,.30);best=t;}
   }
   vec3 signCenter=vec3(0,R()+aa()+.58,0),n;
   float t=boxHit(local,dir,signCenter,vec3(.34,.43,.055),n);
   if(t<best){
     vec2 p=(local+t*dir-signCenter).xy;
     if(n.z<0.)p.x=-p.x;
     float glyph;
     if(i==0){
       float legs=abs(abs(p.x)-(.15-.53*p.y))*.89;
       glyph=min(max(legs,abs(p.y)-.27),max(abs(p.y+.065),abs(p.x)-.15));
     }else{
       float stem=max(abs(p.x+.14),abs(p.y)-.27);
       vec2 q=vec2((p.x+.12)*.86,mod(p.y+.27,.27)-.135);
       float bowl=max(abs(length(q)-.13),-.12-p.x);
       glyph=min(stem,max(bowl,abs(p.y)-.27));
     }
     vec3 base=mix(dye*.33,dye*1.25,abs(n.z)*(1.-smoothstep(.027,.043,glyph)));
     color=shade(base,ry(n,angleHere),rd,t,.35);best=t;
   }
 }
