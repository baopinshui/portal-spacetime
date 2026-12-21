// Intrinsic coordinates on the rounded left end. s runs from the
  // upper plane, across the collar, to the lower plane. The second coordinate
  // is transverse arclength in the orthonormal frame of the moving centre.
  vec2 radial=local.xy-vec2(-R,0.);
  float radius=length(radial);
  float s=kind==2?uv.y*3.14159265*h:(local.z>0.?1.-radius:3.14159265*h+radius-1.);
  float azimuth=atan(radial.y,-radial.x);
  float rho=kind==2?1.-h*sin(3.14159265*uv.y):radius;
  float span=.5*tilePose.y;
  vec2 r=vec2(azimuth*rho,s-tilePose.x);
  float pix=max(.000001,.53*max(fwidth(r.x),fwidth(r.y)));
  vec2 box=abs(r)-span;
  float sd=length(max(box,vec2(0.)))+min(max(box.x,box.y),0.);
  vec3 dye=vec3(.016,.394,.703)*(.72+.28*shade);
  vec3 tinted=vec3(.11,.65,.97)*(.74+.26*shade);
  if(kind==2){
    vec2 grid=vec2(uv.x*(4.*R+6.2831853)*4.,uv.y*10.);
    vec2 cells=abs(fract(grid+.5)-.5)/max(fwidth(grid),vec2(.00001));
    float line=(1.-smoothstep(.28,1.28,min(cells.x,cells.y)));
    paper=mix(paper,vec3(.18,.28,.32),tileFx.y*.38*line);
    float contour=abs(s-.82)/max(fwidth(s),.0001);
    paper=mix(paper,vec3(.24,.33,.39),tileFx.w*.52*(1.-smoothstep(.70,1.72,contour)));
  }
  if(local.x < -R && tilePose.z>0.){
    float w=tilePose.w;
    float fill=1.-smoothstep(-pix,pix,sd);
    float edge=1.-smoothstep(w-pix,w+pix,abs(sd));
    paper=mix(paper,tinted,.24*fill*tilePose.z);
    paper=mix(paper,dye,edge*tilePose.z);
    vec2 p=vec2(r.x-span-.114,r.y);
    float d=max(abs(p.x)-.015,abs(p.y+.041)-.147);
    float head=max(max(abs(p.x)-(.23-p.y)*.56,p.y-.23),.082-p.y);
    paper=mix(paper,dye,(1.-smoothstep(-pix,pix,min(head,d)))*tileFx.x);
    if(tileFx.z>0. && fill>0.){
      // |K|=cos(s0/h)/(h*b). Normalize to the transverse edge at the waist.
      float co=sin(s/h),ratio=co*(1.-h)/(1.-h*co);
      vec2 u=r/span;
      float mag=abs(u.x)*ratio;
      const vec3 stops[6]=vec3[6](vec3(29,54,139),vec3(14,139,212),vec3(30,200,190),vec3(248,224,87),vec3(255,136,48),vec3(227,31,36));
      float idx=5.*clamp(mag,0.,1.);
      int i=min(4,int(idx));
      vec3 field=mix(stops[i],stops[i+1],idx-float(i))/255.;
      float fade=smoothstep(0.,.65,tileFx.z);
      paper=mix(paper,field,fill*fade);
      paper=mix(paper,vec3(.07,.19,.30),edge*fade);
      // Column spacing is uniform in transverse proper distance.
      float row=clamp(round(u.y/.271),-3.,3.);
      float y=abs(u.y-.271*row);
      float column=clamp(floor(abs(u.x)*5.),0.,4.);
      float x=abs(u.x)-(.1+.192*column);
      float strength=(.1+.192*column)*cos(.271*row*span/h)*(1.-h)/(1.-h*cos(.271*row*span/h));
      float size=.056+.117*strength;
      float wd=.026+.015*strength;
      float dx=x-.5*size;
      float shaft=max(y-.008,abs(x+.39*wd)-.5*size+.39*wd);
      float tip=max(-dx-1.28*wd,(y+dx*.825)*.772);
      float mark=min(shaft,tip),aa=pix/span;
      float ink=smoothstep(.32,.90,tileFx.z);
      paper=mix(paper,vec3(.035,.094,.15),ink*(1.-smoothstep(.005-aa,.005+aa,mark)));
      paper=mix(paper,vec3(1.,.993,.945),ink*(1.-smoothstep(-aa,aa,mark)));
    }
  }
