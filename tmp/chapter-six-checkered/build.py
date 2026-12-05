from pathlib import Path
import json,re
w=Path(__file__).resolve().parent;prev=w.parent/'chapter-six-desk-overhead'
def read(n):return (prev/n).read_text('utf-8-sig')
def write(n,s):(w/n).write_text(s,'utf8')
math=(w.parent/'chapter-six-desk-frames/build.py').read_text('utf-8-sig')
exec(math[math.index('import re,'):math.index("(w/'math.json')")].replace("dpi=120","dpi=180").replace("figsize=(18,2.4)","figsize=(19,2.4)"))
exec(math[math.index('def formula'):math.index("D=r")].replace("color='#fffaf0'","color='#f4bdde'").replace("dpi=120","dpi=180"))
assets['force']=formula(r'\vec F_{\mathrm{in}}',27)
write('math.json',json.dumps(assets))
html=read('desk.html')
start=html.index('  function vertex(p,n,uv,color,material){data.push(...scene(p)')
end=html.index('\n',start)
html=html[:start]+'''  let blockUV=null;
  function vertex(p,n,uv,color,material){
    if(material===12){
      const {x,y,W,D,H,ca,sa}=blockUV;
      const dx=p[0]-x,dy=p[1]-y;
      const u=.5+(ca*dx+sa*dy)/W, v=.5+(ca*dy-sa*dx)/D, z=(p[2]-.026)/H;
      const nx=Math.abs(ca*n[0]+sa*n[1]),ny=Math.abs(ca*n[1]-sa*n[0]);
      uv=Math.abs(n[2])>=Math.max(nx,ny)?[u,v]:nx>ny?[v,z]:[u,z];
    }
    data.push(...scene(p),...rotate(n),...uv,...color,material);
  }'''+html[end:]
a=html.index('      const col=i?',html.index('  function blocks(poses)'))
b=html.index('\n    }\n    return new Float32Array',a)
html=html[:a]+'''      const col=i?[.80,.38,.065]:[.045,.35,.64];
      blockUV={x,y,W,D,H,ca:Math.cos(angle),sa:Math.sin(angle)};
      slab(x,y,.026,W,D,H,angle,col,12,.085);'''+html[b:]
mark='float gloss=18.,spec=.035;'
assert html.count(mark)==1
html=html.replace(mark,mark+'''
    if(material==12){
      vec2 cell=clamp(uv,0.0001,0.9999)*5.;
      vec2 wave=cos(3.14159265*(cell-.5));
      vec2 aa=max(fwidth(wave),vec2(.0001));
      vec2 signCell=smoothstep(-aa*.55,aa*.55,wave)*2.-1.;
      float light=.5-.5*signCell.x*signCell.y;
      albedo=mix(albedo,mix(albedo,vec3(1.,.98,.91),.70),light);
    }''')
write('desk.html',html)
s=read('shot.js').replace(')/2)*47',')/2)*73').replace(')/2)*47',')/2)*73')
s=s.replace('(entries.length-1)/2)*47','(entries.length-1)/2)*73').replace('tip=tail+sg*len','tip=tail+sg*len*1.47').replace('sg*15','sg*25').replace('yy-2.6','yy-5').replace('yy+2.6','yy+5').replace('yy-8','yy-15').replace('yy+8','yy+15').replace('tip+sg*10','tip+sg*16').replace("yy-2,43","yy-2,70").replace("ctx.lineWidth=4;ctx.strokeStyle='rgba(17","ctx.lineWidth=5.5;ctx.strokeStyle='rgba(17")
assert ')*73' in s
write('shot.js',s)
for n in ['render.cjs','scout.py','verify.py','proof.jsx','relink.jsx']:write(n,read(n).replace('chapter-six-desk-overhead',w.name))
cuts=json.loads(read('edits.json'));marks=['第六节_棋盘格俯视_惯性系互换','第六节_棋盘格俯视_加速系度规']
enc=read('encode.py')
for row,name in zip(cuts,marks):
 enc=enc.replace(row[3][:-4],name);row[2:]=[row[3],name+'.mp4']
write('edits.json',json.dumps(cuts,ensure_ascii=False))
write('encode.py',enc)
