"""Bind each throat to its own chart. Pair 0 also supplies legacy document defaults."""
edit(12238,'movingMouths(mouths)','movingMouths(mouths?.slice(0,2))')
edit(14164,'movingMouths(mouths)','movingMouths(mouths?.slice(0,2))')
edit(14165,'function setup(g){','function setup(g){if(g.parentAtlas)return setup(g.parentAtlas);')
edit(14165,'active=g.scaled','active=g.distinct||g.scaled')
edit(14165,'if(moving&&!thin','if(!g.distinct&&moving&&!thin')
edit(14165,'g.L=Math.PI*g.h/2;',"""g.L=Math.PI*g.h/2;
 g.cones=new Float32Array(g.shapes.flatMap((_,i)=>{
   const ci=PortalScale.chart(g,i).coneInfo();return ci?[ci.root,ci.k,ci.radius]:[0,0,0];
 }));""")
edit(16487,'if(params.h>=params.a)','if(geometry.hasSingular)')
edit(15701,'if(geometry.scaled||','if(geometry.distinct||geometry.scaled||')
after(16432,"  if(passLocations['uPairCone[0]'])uniform('uPairCone[0]','uniform3fv',geometry.cones);")
edit(16732,'geometry.coneInfo()', 'PortalScale.chart(geometry,state.pair).coneInfo()')
before(16251,"""  if(camera.state.chart){
   const {chart,pair,q}=camera.state,s=PortalScale.chart(target,pair);
   if(!s.L||chart<=2&&(Math.abs(q[2])>s.L||Math.hypot(q[0],q[1])>s.R)||chart===3&&Math.abs(q[0])>s.L||
      chart>=4&&chart<8&&!s.coneInfo())throw Error('新尺寸不包含相机所在的通道位置，请先移出相机。');
  }""")
edit(14607,'(g.R+g.a)','(tr.section.R+tr.section.a)')
edit(14612,'g.R+g.a','tr.section.R+tr.section.a',2)
edit(14617,'C._touchesMouth(f,m,g)','C._touchesMouth(f,m,tr.section)')
L[14614]="  const message=o.name+' 可能与运动门相交。请调整物体位置或门的运动轨迹。';"
edit(14262,'const p=setup(this);','''const p=setup(this),atlas=PortalScale.chart(this,i>>1);
 if(this!==atlas)return atlas.intersectMouth4(i,pos,t,k,max);''')
edit(14304,'if(!hit)break;', 'if(!hit)break;const dest=PortalScale.chart(this,hit.i>>1);')
L[14304]=L[14304].replace('this._enter4(hit','dest._enter4(hit').replace('PassageWalk.enter(this,','PassageWalk.enter(dest,').replace('P.crossThin(this,','P.crossThin(dest,')
for n in range(14305,14337):
    L[n]=L[n].replace('this','localAtlas')
before(14305,'  const localAtlas=PortalScale.chart(this,st.pair);')
edit(14565,'ra=r*g.scales[i].top,rb=r*g.scales[j].top','ra=(g.shapes[i>>1].R+g.shapes[i>>1].a)*g.scales[i].top,rb=(g.shapes[j>>1].R+g.shapes[j>>1].a)*g.scales[j].top')
edit(14565,'P.bounds(t,r*PortalScale.peak(t.m))','P.bounds(t,t===A?ra:rb)')
edit(14565,'[g.mouths[i],g.mouths[j]]','[i,j].map(k=>({...g.mouths[k],pairShape:g.shapes[k>>1]}))')
edit(13095,'S=(R+a)*Math.max(PortalScale.peak(m0),PortalScale.peak(m1))','d0=m0.pairShape||{R,a},d1=m1.pairShape||{R,a},S=Math.max((d0.R+d0.a)*PortalScale.peak(m0),(d1.R+d1.a)*PortalScale.peak(m1))')
for k in [0,1]:
    edit(13100,f'support(m{k},R*PortalScale.peak(m{k}),a*',f'support(m{k},d{k}.R*PortalScale.peak(m{k}),d{k}.a*')
edit(14723,'S=params.R*b,e=(params.R+params.a)*b','dim=geometry.shapes[i>>1],S=dim.R*b,e=(dim.R+dim.a)*b')
edit(14853,'R=params.R*PortalScale.peak(tr.m),a=params.a*PortalScale.peak(tr.m)','dim=geometry.shapes[geometry.proper.tracks.indexOf(tr)>>1],R=dim.R*PortalScale.peak(tr.m),a=dim.a*PortalScale.peak(tr.m)')
edit(16097,'(params.R+params.a+params.R)','(geometry.shapes[i>>1].R*2+geometry.shapes[i>>1].a)')
# Finite bodies use the local chart for each section plane, even when their
# reference event is outside and they cross several pairs over their lifetime.
edit(13341,'_a:geometry.a*PortalScale.peak(m),_R:geometry.R*PortalScale.peak(m)','_shape:geometry.shapes?.[i>>1]||geometry,_a:(geometry.shapes?.[i>>1]||geometry).a*PortalScale.peak(m),_R:(geometry.shapes?.[i>>1]||geometry).R*PortalScale.peak(m)')
edit(13157,'L=g.h*H','L=g.mouths[2*(f.pair||0)]._shape.h*H')
edit(13161,'g.a===0','m._a===0')
edit(13169,'const L=g.h*H;','')
edit(13171,'g.a===0?startMouth:null','startMouth')
before(13173,'    const shape=g.mouths[event.mouth]._shape,L=shape.h*H;')
for n in [13180,13181]:edit(n,'L,g.a','L,shape.a')
after(13187,'  g=g.mouths[2*(f.pair||0)]._shape;')
edit(16737,'geometry.metric(state)','PortalScale.chart(geometry,state.pair).metric(state)')
edit(13227,'if(m.weylScale!==undefined||m.pulse)','g=m._shape||g;if(m.weylScale!==undefined||m.pulse)')
edit(13267,'L=g.h*H,','')
after(13272,'        const L=m._shape.h*H;')
edit(13283,'L,g.a','L,m._shape.a')
after(13290,'        const L=g.mouths[2*(f.pair||0)]._shape.h*H;')
edit(13295,'L,g.a','L,m._shape.a')
after(13314,"""  const section=geometry.shapes?.[pair]||geometry;
  if((m0.weylScale??1)!==(m1.weylScale??1)||ProperPortal.movingMouths([m0,m1]))
    throw Error('循环时钟需要等大静止门。请先取消勾选该门对的循环时钟。');""")
for n in [13319,13321,13322]:
    L[n]=L[n].replace('geometry.a','section.a').replace('geometry.h','section.h').replace('geometry.R','section.R')
edit(13320,'geometry.mouths[i],geometry','geometry.mouths[i],geometry.shapes?.[i>>1]||geometry')
after(14738,"    if(o.loopPair!==undefined&&o.suspended)continue;")
edit(13704,'const p=g,R=p.R,a=p.a,h=p.h,st=camera.state;', 'const st=camera.state;let {R,a,h}=g.shapes?.[st.pair||0]||g;')
edit(13715,'pair=Math.floor(i/2);','pair=Math.floor(i/2);h=g.shapes?.[pair]?.h??h;')
edit(16969,'actual,params','actual,geometry.shapes[actual.pair]||params')
edit(16236,'params.h=target.h;', 'params={R:target.R,a:target.a,h:target.h};')
edit(16241,'applyMouthConfiguration(next)','applyMouthConfiguration(next,dimensions=params,animate=true)')
edit(16242,'...params','...dimensions')
L[16255]=""" const transitionPair=animate?target.shapes.findIndex((s,i)=>target.proper.pairs[i]&&previous.shapes[i]&&
   Math.abs(s.h-previous.shapes[i].h)>1e-12*Math.max(s.a,s.h,previous.shapes[i].h)):-1;
 if(transitionPair>=0){"""
L[16256]="  motionShapeTransition={start:performance.now(),pair:transitionPair,from:previous.shapes[transitionPair].h,target,built};"
L[16269]="""  if(u<1){
   const {pair,from,target}=transition,base={...params},next=structuredClone(geometry.mouths);
   for(let j=1;j<geometry.shapes.length;j++)writeShape(next,base,j,geometry.shapes[j]);
   writeShape(next,base,pair,{...geometry.shapes[pair],h:from+(target.shapes[pair].h-from)*f});
   applyMouthConfiguration(next,base,false);
  }"""
edit(16242," const target=", """ if(animate)cancelMotionShapeTransition();
 if(dimensions===params&&next.length===geometry.mouths.length){
  for(let j=1;j<geometry.shapes.length;j++)if(!next[2*j].pairShape)writeShape(next,{},j,geometry.shapes[j]);
 }
 const target=""")
edit(16487,'if(geometry.scaled||','if(geometry.distinct||geometry.scaled||')
after(16431,"  if(passLocations['uPairShape[0]'])uniform('uPairShape[0]','uniform3fv',geometry.pairUniforms);")
for n in [16733,16734]:
    L[n]=L[n].replace('geometry.L','PortalScale.chart(geometry,state.pair).L').replace('params.R','PortalScale.chart(geometry,state.pair).R')

def pair_programs(html):
    import re
    def program(m):
        s=m[2]
        special=any(name in m[1] for name in ('singularFragmentShader','thinFragmentShader'))
        if 'uniform vec4 uScaleMap[' not in s and not special:return m[0]
        # Exterior candidates have their own dimensions. Cache the winner's
        # chart once on entry, outside the integration stages.
        s=s.replace('uniform vec3 uParams;', 'uniform vec3 uPairShape[8];\nvec3 uParams;')
        s=re.sub(r'rayPair=(?:m/2|uCamPair);',r'\g<0>uParams=uPairShape[rayPair];',s)
        if special:
            # The thin and cone solvers use the current section inside
            # their hit functions. Restore the nearest one before crossing.
            s=re.sub(r'float tm=(?:pmHit|mouthHit)\(',r'uParams=uPairShape[m/2];\g<0>',s)
            s=s.replace('tp=tm;hitMouth=m;}}','tp=tm;hitMouth=m;}}uParams=uPairShape[hitMouth/2];')
            s=s.replace('uniform vec3 uCone;', 'uniform vec3 uPairCone[8];\n#define uCone uPairCone[rayPair]\n')
        head,main=s.split('void main(){',1)
        lines=head.splitlines()
        for i,line in enumerate(lines):
            if ('uScaleMap[m' in line or 'mouthDim=uParams*sc.x' in line or
                'uParams.x*length(n.xy)' in line or 'uPulse[m].x>0.?atLocal' in line):
                lines[i]=line.replace('uParams','uPairShape[m/2]')
        main=main.replace('  float L=HALFPI*uParams.z;','')

        main,n=re.subn(r'for\(int iter=0;iter<uBudget[^{]*\{',r'\g<0>\n    float L=HALFPI*uParams.z;',main)
        assert n==1,m[1]
        return m[1]+'\n'.join(lines)+'\nvoid main(){'+main+'</script>'
    return re.sub(r'(<script id="[^"]+" type="x-shader/x-fragment">)(.*?)</script>',program,html,flags=re.S)
