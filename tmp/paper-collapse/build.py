from pathlib import Path
import re
root=Path('tmp/paper-collapse')
src=Path('tmp/stress21')
h=(src/'desk.html').read_text(encoding='utf-8')
a=h.index('void main(){',h.index('const inkRadius=.019;'))
h=h[:a]+'''uniform vec2 cageState;
uniform vec2 cagePixels;
vec3 cageWorld(vec3 p){
  vec2 xy=p.xy;
  float w=exp(-dot(xy*vec2(.29,.41),xy*vec2(.29,.41)));
  p.xy*=1.-cageState.x*(.39+.49*w);
  p.z=.08+(p.z-.08)*(1.-.33*cageState.x)-cageState.x*1.49*w;
  p.z+=paperLift;
  return mix(vec3(0.,stock.w+1.57079632679*stock.y,.045-stock.y),p,.5);
}
vec4 cageClip(vec3 p){
  vec3 d=cageWorld(p)-eye;
  float z=dot(d,forward);
  return vec4(dot(d,right)*lens.x,dot(d,up)*lens.y,lens.z*z+lens.w,z);
}
'''+h[a:]
h=h.replace('  if(kind==0)world.z+=deskZ;', '''  if(kind==5){
    vec4 q=cageClip(position),a=cageClip(position-.025*normal),b=cageClip(position+.025*normal);
    vec2 tangent=(b.xy/b.w-a.xy/a.w)*cagePixels;
    vec2 side=vec2(-tangent.y,tangent.x)/max(length(tangent),.00001);
    q.xy+=side*chart.x*mix(2.15,2.85,chart.y)*2./cagePixels*q.w;
    gl_Position=q;return;
  }
  if(kind==0)world.z+=deskZ;''')
h=h.replace('void main(){\n  float run=uv.x','''uniform vec2 cageState;
void main(){
  if(kind==5){
    float edge=abs(uv.x);
    float core=1.-smoothstep(.42,.77,edge);
    vec3 dye=mix(vec3(.12,.27,.30),vec3(.80,.99,.98),core);
    color=vec4(dye,cageState.y*mix(.68,.95,uv.y)*(1.-smoothstep(.70,1.,edge)));return;
  }
  float run=uv.x''')
h=h.replace(' gridStrength stressPalette ',' cageState cagePixels gridStrength stressPalette ')
a=h.index('function shadowTarget(gl)')
h=h[:a]+'''// Sample each spatial grid line so contraction can bend it between intersections.
function cageGeometry(gl){
  const dims=[7,5,3],lo=[-4.28,-2.83,-.52],hi=[4.28,3.18,2.16],data=[];
  for(let axis=0;axis<3;axis++){
    const j=(axis+1)%3,k=(axis+2)%3,n=[0,0,0];n[axis]=1;
    for(let u=0;u<=dims[j];u++)for(let v=0;v<=dims[k];v++){
      const edge=Number((u==0||u==dims[j])&&(v==0||v==dims[k]));
      function vertex(t,side){
        let p=[0,0,0];p[axis]=lo[axis]+(hi[axis]-lo[axis])*t;
        p[j]=lo[j]+(hi[j]-lo[j])*u/dims[j];p[k]=lo[k]+(hi[k]-lo[k])*v/dims[k];
        data.push(...p,...n,side,edge);
      }
      for(let i=0;i<40;i++){
        let a=i/40,b=(i+1)/40;
        vertex(a,-1);vertex(a,1);vertex(b,-1);vertex(b,-1);vertex(a,1);vertex(b,1);
      }
    }
  }
  let mesh=geometryBuffer(gl,false);
  gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(data),gl.STATIC_DRAW);
  return {vao:mesh.vao,count:data.length/8};
}
'''+h[a:]
h=h.replace('  paperTexture(gl);root.PortalDesk.textures(gl);','  const cage=cageGeometry(gl);\n  paperTexture(gl);root.PortalDesk.textures(gl);')
a=h.index('    return canvas;',h.index('if(s.ink>0){',h.index('function drawPaper(){')))
h=h[:a]+'''    if(s.cage && s.cage[1]>0){
      gl.bindVertexArray(cage.vao);gl.uniform1i(U.kind,5);
      gl.uniform2fv(U.cageState,s.cage);gl.uniform2f(U.cagePixels,width,height);
      gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);
      gl.depthMask(false);gl.drawArrays(gl.TRIANGLES,0,cage.count);
      gl.depthMask(true);gl.disable(gl.BLEND);
    }
'''+h[a:]
(root/'desk.html').write_text(h,encoding='utf-8')
# Regenerate the legend at the same pixel coordinates and scale as the existing one.
part=(src/'direction.py').read_text(encoding='utf-8-sig').split('ns={};exec(part,ns)')[0]
d={};exec(part,d)
legend=d['part'].replace("'静能密度'","'2+1d静能密度'")
exec(legend,d)
scene=(src/'scene.js').read_text(encoding='utf-8')
scene=re.sub(r'data:image/png;base64,[A-Za-z0-9+/=]+','data:image/png;base64,'+d['b64'],scene,count=1)
scene=scene.replace('const target=add(wideAim,[0,0,.62]);','const orbit=ease(737,1150,k);\n   const target=add(wideAim,[0,0,.62-.26*orbit]);')
scene=scene.replace('166+7*drift','166+7*drift+8.5*orbit').replace('38*rad,5.65','(38+3.5*orbit)*rad,5.65+.98*orbit')
scene=scene.replace('stressGain:ease','cage:[ease(761,1140,k),ease(737,810,k)],stressGain:ease')
scene=scene.replace('ctx.save();ctx.globalAlpha=ease(1021,1066,k);','''const cross=ease(887,923,k);
   if(cross>0){
     ctx.save();ctx.globalAlpha=cross;ctx.translate(1610,446);ctx.lineCap='round';
     ctx.beginPath();ctx.arc(0,0,47,0,2*Math.PI);ctx.fillStyle='rgba(10,27,28,.82)';ctx.fill();
     ctx.beginPath();ctx.moveTo(-22,-22);ctx.lineTo(22,22);ctx.moveTo(-22,22);ctx.lineTo(22,-22);
     ctx.strokeStyle='#ff211f';ctx.lineWidth=12;ctx.stroke();ctx.restore();
   }
   ctx.save();ctx.globalAlpha=ease(1250,1291,k);''')
(root/'scene.js').write_text(scene,encoding='utf-8')
js=(src/'render.cjs').read_text(encoding='utf-8-sig').replace('length:1067','length:1292').replace('paper-energy.mp4','plate.mp4').replace('[0,85,191,398,579]','[620,737,811,900,995,1140,1249]')
(root/'render.cjs').write_text(js,encoding='utf-8')
