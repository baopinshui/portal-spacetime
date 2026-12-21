from pathlib import Path
w=Path(__file__).resolve().parent;src=w.parent/'tabletop-portal-reconstruction'
mesh=(src/'mesh.js').read_text('utf-8-sig').replace('    try{','    try{\n'+(w/'lesson-mesh.js').read_text('utf-8-sig'))
start=mesh.index('      function diskFace(');end=mesh.index('      const solid=data.length/12;',mesh.index('      const point=(r,t,d)=>add(D',start))
mesh=mesh[:start]+'''      function disk(polyCenter,angle,rad,index){
        const plane=gates[index];
        function draw(polygon3,n,col){
          for(const sign of [1,-1]){
            let part=halfSpace(polygon3,plane,sign);
            if(sign<0)part=part.map(p=>state.map(p,index));
            polygon(part,sign>0?n:state.vector(n,index),col);
          }
        }
        const pt=(rho,t,h)=>add(polyCenter,[rho*Math.cos(t),rho*Math.sin(t),h]);
        for(let j=0;j<128;j++){
          const t=angle+tau*j/128,u=t+tau/128,mid=(t+u)/2;
          const fraction=(j+.5)/128,grey=.032+.928*(q.whiteAfter?1-fraction:fraction),color=[grey,grey,grey];
          for(const side of [-1,1]){
            const h=side*.0031,normal=[0,0,side];
            draw([pt(0,t,h),pt(rad*.963,t,h),pt(rad*.963,u,h)],normal,color);
            draw([pt(rad*.963,t,h),pt(rad,t,h),pt(rad,u,h),pt(rad*.963,u,h)],normal,graphite);
          }
          draw([pt(rad,t,.0031),pt(rad,u,.0031),pt(rad,u,-.0031),pt(rad,t,-.0031)],[Math.cos(mid),Math.sin(mid),0],graphite);
        }
      }
      if(state.disks){for(const d of state.disks)disk(d.c,d.phase,d.radius,0);}
      else disk(D,q.phase,rad,1);
'''+mesh[end:]
mesh=mesh.replace('      if(state.disks){', '''      if(state.trace)for(const path of state.trace){
        for(let j=1;j<path.length;j++){
          const a=path[j-1],b=path[j];if(Math.hypot(...sub(a,b))<.0001)continue;
          tube(loc(a),loc(b),.009*size,.009*size,[.97,.97,.95],M.led,8,true);
        }
      }
      if(state.disks){''')
a=mesh.index('      function clip(poly,sign){');b=mesh.index('      function disk(',a);mesh=mesh[:a]+mesh[b:]
html=(src/'desk.html').read_text('utf8').replace((src/'mesh.js').read_text('utf-8-sig'),mesh)
assert 'function halfSpace' in html
html=html.replace('flat out vec4 surface;', 'flat out vec4 surface;out float shearRatio;').replace('surface=finish;', 'surface=finish;shearRatio=finish.r;')
html=html.replace('flat in vec4 surface;', 'flat in vec4 surface;in float shearRatio;')
html=html.replace('if(material==1){\n      float grit=', '''if(material==23){
      float ratio=clamp(abs(shearRatio),0.,1.);
      albedo=clamp(1.5-abs(4.*ratio-vec3(3.,2.,1.)),0.,1.);
      vec2 cell=clamp(uv,.0001,.9999)*4.;
      vec2 wave=sin(3.14159265*cell);
      vec2 aa=max(fwidth(wave),vec2(.0001));
      vec2 signs=smoothstep(-aa*.5,aa*.5,wave)*2.-1.;
      albedo*=mix(.73,1.,.5-.5*signs.x*signs.y);
    }else if(material==1){
      float grit=''')
old=(w.parent/'desk-portal-light/desk.html').read_text('utf8')
start=old.index('    if(material==23){');end=old.index('    float contact=',start)
lighting=old[start:end].replace('material==23','material==23 || material==24')
html=html.replace('    float contact=material==1',lighting+'    float contact=material==1')
html=html.replace('</body>','<script>window.shearSolution='+(w/'shear.json').read_text('utf8')+';</script></body>')
(w/'desk.html').write_text(html,'utf8')
driver=(src/'render.cjs').read_text('utf8')
driver=driver.replace("path.join(dir,'fit.json')","path.resolve(dir,'../tabletop-portal-reconstruction/fit.json')")
a=driver.index('const frames=scout?');b=driver.index('ws.close();',a)
driver=driver[:a]+"""const frames=scout?[0,42,84,148,192,218,255,291,363,420,463,495,543,595,630,674,715,748,795,853,914]:Array.from({length:process.argv.includes('--blocks')?467:915},(_,i)=>i);
for(const k of frames){
 const data=await ev('renderLesson('+k+','+(scout?960:1920)+')');fs.writeFileSync(path.join(out,String(k).padStart(4,'0')+'.jpg'),Buffer.from(data,'base64'));
 if(k%100===0)console.log(k);
}
console.log(await ev('JSON.stringify(window.depthAudit)'));
"""+driver[b:];(w/'render.cjs').write_text(driver,'utf8')
