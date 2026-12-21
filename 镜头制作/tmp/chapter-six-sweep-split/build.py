from pathlib import Path
import re,json
w=Path(__file__).resolve().parent;prev=w.parent/'chapter-six-checkered';old=w.parent/'chapter-six-desk-frames'
def read(p):return p.read_text('utf-8-sig')
def put(n,s):(w/n).write_text(s,'utf8')
html=read(prev/'desk.html')
mark='      const [x,y,contract]=p, W=1.09*contract,D=1.09,H=1.09,angle=-.08;'
assert html.count(mark)==1
html=html.replace(mark,'''      const shrink=window.blockScale??1;
      if(shrink<=0)continue;
      const [x,y,contract]=p,W=1.09*contract*shrink,D=1.09*shrink,H=1.09*shrink,angle=-.08;''').replace('col,12,.085);','col,12,.085*shrink);')
mark='    return new Float32Array(data);\n  }\n  return {blocks,'
assert html.count(mark)==1
html=html.replace(mark,'''    if(window.diagramSheet){const {x,y,w,h,angle}=window.diagramSheet;
      slab(x,y,.030,w,h,.025,angle,[.91,.885,.80],13,.018);
    }
    return new Float32Array(data);
  }
  return {blocks,''')
html=html.replace('if(material==12){','if(material==13){albedo*=.993+.014*noisePaper(p.xy*26.);gloss=10.;spec=.014;}\n    if(material==12){')
put('desk.html',html)
script=read(prev/'shot.js').replace('window.deskFrame=async(k,bg)=>{','window.splitDesk=async(j,leftImage)=>{\n   const coast= Math.min(j,40)/40;\n   const k=633+40*(coast-integrated(coast));')
script=script.replace('const integral=u=>','const integrated=u=>u**6-3*u**5+2.5*u**4;\n const integral=u=>')
mark='const center=[s.look[0],.86+.37*(s.look[1]-yNeutral),.50],eye=add(center,[0,0,10.4]);'
script=script.replace(mark,'''const home=[.65,1,.50],center=mix([s.look[0],.86+.37*(s.look[1]-yNeutral),.50],home,ease(j,7,92)),eye=add(center,[0,0,10.4]);
   window.blockScale=1-ease(j,7,48);
   const sheet={x:home[0],y:home[1]+7.95*(1-ease(j,29,98)),w:5.76,h:6.48,angle:-.026};
   window.diagramSheet=j<28?null:sheet;''')
script=script.replace('ctx.fillStyle=shade;ctx.fillRect(0,0,W,275);','ctx.globalAlpha=1-ease(j,2,33);ctx.fillStyle=shade;ctx.fillRect(0,0,W,275);ctx.globalAlpha=1;')
script=script.replace('ctx.globalAlpha=factor;ctx.drawImage(im','ctx.globalAlpha=factor*(1-ease(j,2,33));ctx.drawImage(im')
script=script.replace("ease(k,446,468));","ease(k,446,468)*(1-ease(j,2,29)));")
a=script.index('   const slide=Math.round(W*');b=script.index('   return film.',a)
script=script[:a]+'''   if(j>=72)drawMap(ctx,project,sheet,j);
   const edge=Math.round(960*ease(j,0,71));
   final.globalAlpha=1;final.drawImage(desk,edge/2,0);
   if(edge){const img=await readImage('data:image/jpeg;base64,'+leftImage);
     final.drawImage(img,edge-960,0,960,1080);
     final.fillStyle='rgba(38,47,47,.68)';final.fillRect(edge-2,0,4,1080);
     final.fillStyle='#f5f1df';final.fillRect(edge-1,0,2,1080);}
'''+script[b:]
put('shot.js',read(w/'map.js')+'\n'+script)
put('math.json',read(prev/'math.json'))
r=read(prev/'render.cjs')
r=r.replace("path.join(dir,'chrome-')","path.join(dir,'cache','chrome-')").replace("path.join(dir,scout?'scout':'delivery')","path.join(dir,'cache',scout?'scout':'delivery')")
r=r.replace('[0,23,44,72,114,158,192,246,278,319,386,438,480,550,633]','[0,15,32,54,71,91,119,186,240,300,345,366,380,408,465,542]').replace('length:634','length:543')
a=r.index('const bg=k<43?');b=r.index("fs.writeFileSync(f,",a)
r=r[:a]+"""const bg=fs.readFileSync(path.join(dir,'cache','left','f'+String(k).padStart(4,'0')+'.jpg')).toString('base64');
"""+r[b:]
r=r.replace("'deskFrame('+k","'splitDesk('+k")
put('render.cjs',r)
cuts=[(0,187,'第六节_A门前等待与纸面分屏'),(187,543,'第六节_纸面演示惯性门扫过与飞出')]
enc=read(prev/'encode.py').replace("w/'delivery'","w/'cache'/'delivery'")
put('encode.py',re.sub(r'^cuts=.*$',f'cuts={cuts!r}',enc,flags=re.M))
s=read(old/'install.jsx').replace('chapter-six-desk-frames',w.name).replace('第六节_B门频移_原速','第六节_棋盘格俯视_加速系度规').replace('a===79673&&b===79898','a===80176&&b===80532').replace('a<80532&&b>79898','a<81075&&b>80532')
put('install.jsx',re.sub('var edits=.*?;', 'var edits='+json.dumps([[80532+a,80532+b,n+'.mp4'] for a,b,n in cuts],ensure_ascii=False)+';',s))
