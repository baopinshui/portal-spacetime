from pathlib import Path
d=Path('tmp/desk-color')
def read(p):return Path(p).read_text(encoding='utf-8-sig')
def write(p,t): (d/p).write_text(t,encoding='utf-8')
h=read('tmp/desk-properties/desk-shell.html')
def edit(a,b):
 global h
 assert h.count(a)==1,a
 h=h.replace(a,b)
edit('35,16.2,.33,0,[.32,.314,.30],M.desk,.18);','35,16.2,.33,0,[.61,.365,.205],M.wood,.18);\n  slab(0,1.0,.002,18.4,9.8,.024,0,[.105,.47,.435],M.desk,.38);')
edit('const ink=[.115,.132,.14],olive=[.19,.218,.16],rust=[.31,.184,.146]','const ink=[.13,.26,.43],olive=[.27,.43,.24],rust=[.59,.265,.14]')
edit('float ambient=.11+.085*max(n.z,0.)+.15*bounced;', 'float ambient=.26+.23*max(n.z,0.)+.18*bounced;')
edit('vec3(1.,.70,.42)*key','vec3(.14,.20,.25)*max(dot(n,normalize(vec3(.5,-.45,.75))),0.)+vec3(1.,.80,.58)*1.23*key')
edit('float contact=material==1 && n.z>.94?texture(contacts,uv).r:1.;','''float contact=material==1 && n.z>.94?texture(contacts,(vec2((uv.x-.5)*18.4,(uv.y-.5)*9.8-1.05)/vec2(35.,16.2))+.5).r:1.;''')
edit('uniform float roomScale,deskZ;', 'uniform float roomScale,deskZ;\nuniform vec4 markerA,markerB,castState;')
edit('barA barB shelfLight\'.split','barA barB shelfLight markerA markerB castState\'.split')
edit('albedo*=1.+grit;gloss=7.;spec=.055;', '''albedo*=1.+grit*.52;gloss=11.;spec=.024;
      vec2 mat=(uv-.5)*vec2(18.4,9.8);
      vec2 inset=abs(mat)-vec2(8.78,4.48);
      float edge=length(max(inset,0.))+min(max(inset.x,inset.y),0.)-.24;
      albedo=mix(albedo,vec3(.45,.63,.48),.52*(1.-smoothstep(.008,.023,abs(edge))));''')
edit('vec3 toShelf=(shelfLight-world)/roomScale;', '''if(material==1 && n.z>.94){
      vec2 table=(uv-.5)*vec2(18.4,9.8)+vec2(0.,1.);
      float shade=0.;
      for(int j=0;j<2;j++){
        vec4 obj=j==0?markerA:markerB;
        vec2 tangent=vec2(cos(obj.w),sin(obj.w)), normal=vec2(-tangent.y,tangent.x);
        vec2 travel=(obj.xy-vec2(-3.4,4.18))/(6.1-obj.z);
        vec2 delta=table-(obj.xy+obj.z*travel);
        // The shadow of an upright disk spans its horizontal diameter and its projected vertical radius.
        float det=dot(normal,travel);
        vec2 xy=vec2(dot(delta,tangent)-dot(delta,normal)*dot(tangent,travel)*det/(det*det+.020),dot(delta,normal)*inversesqrt(det*det+.020));
        float r=length(xy)/castState.z;
        float penumbra=1.-smoothstep(.76,1.19,r);
        float base=exp(-dot(table-obj.xy,table-obj.xy)*.75);
        shade+=castState.x*(.24*penumbra+.077*base);
      }
      vec2 q=(table-vec2(.34,.29))/vec2(4.1,2.);
      shade+=castState.y*.14*exp(-1.25*dot(q,q));linear*=1.-min(.47,shade);
    }
    vec3 toShelf=(shelfLight-world)/roomScale;''')
edit('gl.uniform1f(U.deskZ,deskZ);', '''const scn=window.castState || [[0,0,2,0],[0,0,2,0],[0,0,1.27,0]];
    gl.uniform4fv(U.markerA,scn[0]);gl.uniform4fv(U.markerB,scn[1]);gl.uniform4fv(U.castState,scn[2]);
    gl.uniform1f(U.deskZ,deskZ);''')
edit('let key,g,ranges,ratio,track,desk;', 'let key,g,ranges,ratio,track,desk,shadowBuilt=false;')
edit('gl.bindFramebuffer(gl.FRAMEBUFFER,depth.framebuffer);\n    gl.clear','if(!shadowBuilt){gl.bindFramebuffer(gl.FRAMEBUFFER,depth.framebuffer);\n    gl.clear')
edit('gl.disable(gl.POLYGON_OFFSET_FILL);\n    gl.bindFramebuffer','gl.disable(gl.POLYGON_OFFSET_FILL);shadowBuilt=true;}\n    gl.bindFramebuffer')
edit('  paper(8.7,6.7,.012,3.65,4.65,.10,1);paper(8.8,6.4,.031,3.4,4.38,-.22,3);','  // Paper stacks that straddle the mat are supported by the mat top.\n  const matTop=.002+.024, tabBottom=matTop+.002, tabTop=tabBottom+.018;\n  const sheet=tabTop+.004, nextSheet=sheet+.014+.004;\n  paper(8.7,6.7,sheet,3.65,4.65,.10,1);paper(8.8,6.4,nextSheet,3.4,4.38,-.22,3);')
edit('  book(10.5,7.05,.06,3.33,4.0,.63,-.48,ink);\n  book(10.33,7.15,.69,3.12,3.88,.59,-.67,ink,4);','  const rearBook=nextSheet+.014+.004;\n  book(10.5,7.05,rearBook,3.33,4.0,.63,-.48,ink);\n  book(10.33,7.15,rearBook+.63,3.12,3.88,.59,-.67,ink,4);')
edit('  for(const [x,y,a] of [[8.18,-4.36,-.16],[8.01,4.08,-.2],[12.3,4.76,.7]])\n    slab(x,y,.013,.91,.31,.018,a,[.79,.67,.34],M.matte,.008);','  for(const [x,y,a,z] of [[8.18,-4.36,-.16,tabBottom],[8.01,4.08,-.2,tabBottom],[12.3,4.76,.7,.013]])\n    slab(x,y,z,.91,.31,.018,a,[.79,.67,.34],M.matte,.008);')
edit('paper(-9.7,-3.96,.016','paper(-9.7,-3.96,matTop+.004')
edit('paper(-8.45,-4.30,.036','paper(-8.45,-4.30,matTop+.024')
edit('book(-10.03,-3.72,.057','book(-10.03,-3.72,matTop+.045')
edit('[-9.85,-5.16,.416],[-9.93,-2.6,.42]','[-9.85,-5.16,matTop+.404],[-9.93,-2.6,matTop+.408]')
edit('paper(10.4,-4.06,.018','paper(10.4,-4.06,sheet')
edit('paper(11.35,-3.83,.038','paper(11.35,-3.83,nextSheet')
edit('paper(9.60,-3.69,.060','paper(9.60,-3.69,nextSheet+.018')
edit('[9.05,-4.90,.155],[10.93,-3.32,.175]','[9.05,-4.90,nextSheet+.135],[10.93,-3.32,nextSheet+.155]')
write('desk.html',h)
s=read('tmp/desk-fixboost/final-oriented.js')
shell=read('tmp/desk-properties/shell.js').replace('(.30,.29,.29)','(.50,.53,.56)').replace('(1.10,.83,.56)','(1.24,1.00,.76)')
s=s.replace('window.drawProperties=',shell+'\nwindow.drawProperties=')
a=s.index('      const circ=A.map');b=s.index('\n     }',a)
s=s[:a]+'      drawShell(c[i],eye,F,R,U,1.27*scale,project,disk);'+s[b:]
a=s.index('const focus=');b=s.index('const color=',a)
s=s[:a]+'''const target=[0,1.1,1.27],home=[[-2.74,.44,1.99],[2.73,1.72,1.99]];
'''+s[b:]
a=s.index(' const f=4339+n');b=s.index(' const F=unit',a)
s=s[:a]+''' const f=4339+n,t=n/60,k=n+716;
 const v=Math.min(1,Math.max(0,k/180)),settle=v**3*(10-15*v+6*v*v);
 const focus=mix([-.2,1.45,.52],target,settle);
 const az=(n<0?-4+2.15*k/60:-4+2.15*716/60+.64*t+1.51*1.8*(1-Math.exp(-t/1.8)))*rad;
 const alt=lerp(49*rad,28*rad,settle),dist=lerp(24.5,15.1,settle);
 const eye=add(focus,mul([Math.cos(alt)*Math.sin(az),-Math.cos(alt)*Math.cos(az),Math.sin(alt)],dist));
'''+s[b:]
s=s.replace(' g.drawImage(plate(eye,focus,1920,1080),0,0);','')
a=s.index(' const scale=');b=s.index(' const side=',a)
s=s[:a]+' const scale=1+.12*intro;\n'+s[b:]
s=s.replace('const initial=mix(h,add(focus,add(mul(R,i?2.90:-2.90),[0,0,.48])),intro);','const initial=add(h,[0,0,.19*intro]);')
s=s.replace('mul(R,.55*slide+spread)','mul([.94,.342,0],.55*slide+spread)').replace('mul(R,i?-.40*ind2:-.48*independent)','mul([.94,.342,0],i?-.40*ind2:-.48*independent)')
s=s.replace('facing=az+(i?-.14:.14)','facing=.51+(i?-.22:.20)')
s=s.replace(' const axes=bases.map', ''' const wave=smooth(177,233,k),morph=smooth(438,546,k),grid=smooth(510,591,k),face=smooth(.52,1,morph);
 window.castState=[...c.map((p,i)=>[...p,bases[i]]),[face,wave*(1-morph),1.27*scale,0]];
 g.drawImage(plate(eye,focus,1920,1080),0,0);
 const axes=bases.map''')
s=s.replace(' for(const i of [1,0]){',read('tmp/desk-color/intro.js')+'\n for(const i of [1,0].sort((a,b)=>dot(sub(c[b],c[a]),F))){')
s=s.replace('const cube=(1-disk)','const cube=grid*(1-disk)').replace('faceWeight=1-sphere','faceWeight=face*(1-sphere)')
write('scene.js',s)
r=read('tmp/desk-fixboost/oriented.cjs').replace('final-oriented.js','scene.js').replace('returnByValue:true','returnByValue:true,awaitPromise:true')
a=r.index('const check=');b=r.index('const end=',a)
r=r[:a]+'''const titleData=fs.readFileSync(path.join(dir,'../desk-descend-close/title.png')).toString('base64');
await ev('new Promise((resolve,reject)=>{window.card=new Image();card.onload=()=>resolve(true);card.onerror=reject;card.src="data:image/png;base64,'+titleData+'"})');
const check=process.argv.includes('--check'),intro=process.argv.includes('--intro');
const frames=check?[-716,-675,-405,-185,-1,0,350,800,1450,2375,2490,2860]:Array.from({length:intro?716:2901},(_,n)=>intro?n-716:n);
'''+r[b:]
r=r.replace("'-an','-c:v'", "'-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v'").replace("'oriented.mp4'","intro?'intro.mp4':'properties.mp4'")
write('render.cjs',r)
