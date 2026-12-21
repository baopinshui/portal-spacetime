from pathlib import Path
d=Path('tmp/desk-halves');old=Path('tmp/desk-insert')
h=(old/'desk.html').read_text(encoding='utf8')
def change(a,b):
 global h
 assert h.count(a)==1,a
 h=h.replace(a,b)
a=h.index('    float halfWidth=mix(.069,');b=h.index('    float c=B*.5',a);h=h[:a]+h[b:]
change('vec3 dye=vec3(.84,.12,.13);color=vec4(mix(paper,dye,taper*band*observer.y),1.);return;', '''vec3 dye=vec3(.88,.14,.15)*(.82+.18*shade-.15*curved*(1.-observer.x));color=vec4(mix(paper,dye,band*observer.y),1.);return;''')
a=h.index('  if(kind==2 && local.y<0. && observer.y>0.)');b=h.index('  color=vec4(paper,1.);',a)
h=h[:a]+'''  if(kind==2 && observer.y>0.){
    // Both complete straight runs of the stadium, including both meridian halves.
    float perimeter=4.*R+6.2831853,s=uv.x*perimeter;
    float nearDist=min(s,perimeter-s)-R, farDist=abs(s-.5*perimeter)-R;
    float aa=max(.0001,fwidth(s));
    float nearWall=1.-smoothstep(-aa,aa,nearDist),farWall=1.-smoothstep(-aa,aa,farDist);
    float left=mix(-R,.5-.525,observer.w),right=mix(R,.5+.525,observer.w);
    float dx=max(left-local.x,local.x-right),ax=max(.0001,fwidth(local.x));
    float crop=1.-smoothstep(-ax,ax,dx);
    float coverage=max(nearWall*crop,farWall);
    float curved=pow(sin(3.14159265*uv.y),2.);
    vec3 pigment=vec3(.88,.14,.15)*(.82+.18*shade-.15*curved);
    paper=mix(paper,pigment,coverage*observer.y);
  }
'''+h[b:]
(d/'desk.html').write_text(h,encoding='utf8')
s=(old/'scene.js').read_text(encoding='utf8')
s=s.replace('const reveal=ease(284,338,k),unroll=ease(352,439,k);','const u=k+5,restore=ease(85,187,u),reveal=ease(293,365,k),unroll=ease(372,452,k);')
s=s.replace('model([.25,-.25,.06],lift)','model([.52,.04,.10],lift)').replace('129*rad,37*rad,5.48','96*rad,60*rad,6.15')
s=s.replace('ease(91,221,k)','ease(106,277,u)').replace('ease(243,369,k)','ease(279,373,k)')
s=s.replace('ease(158,220,k)','ease(192,260,u)').replace('1-ease(100,161,k)','0')
s=s.replace('observer:[unroll,mark,slide,0]','observer:[unroll,mark,slide,ease(299,359,k)]')
a=s.index('   if(reveal<1){const full=',s.index(' window.drawNext=k=>'))
s=s[:a]+'''   if(restore<1){
     state.focusOnly=true;state.gridStrength=1-ease(90,177,u);
     const cut=portalEmbedding.renderFrame(0,1920,1080);
     if(restore===0)return cut;
     ctx.globalAlpha=1;ctx.drawImage(cut,0,0);state.focusOnly=false;
     const whole=portalEmbedding.renderFrame(0,1920,1080);
     ctx.globalAlpha=restore;ctx.drawImage(whole,0,0);ctx.globalAlpha=1;return composite;
   }
'''+s[a:]
s=s.replace('ease(439,476,k)','ease(452,484,k)').replace('ease(476,526,k)','ease(484,526,k)')
s=s.replace('.045+.25*unroll','.045+.25*unroll-.91*Math.sin(Math.PI*unroll)').replace('2.28+.30*unroll','2.28+.30*unroll+.58*Math.sin(Math.PI*unroll)')
(d/'scene.js').write_text(s,encoding='utf8')
r=(old/'render.cjs').read_text(encoding='utf8').replace('[91,158,214,264,308,348,382,415,440,475,518,553,600]','[80,113,151,193,215,249,272,308,329,347,366,397,452,515,600]').replace('length:512','length:522').replace('=>91+i','=>80+i')
(d/'render.cjs').write_text(r,encoding='utf8')


