from pathlib import Path
import json
w=Path(__file__).resolve().parent
old=w.parent/'chapter-seven-gel-title'
s=(old/'shot.html').read_text('utf8')
# Restore the native material palette, lighting, exposure and display transform
# used in the reference clip while preserving the per-fragment title field.
i=s.index('vec3 chapterPalette(')
while i>=0:
 j=s.index('uniform int uRimEnabled',i);s=s[:i]+s[j:];i=s.find('vec3 chapterPalette(')
s=s.replace('solidColor=chapterPalette(stress/uSolidRange.x);','solidColor=esPalette(stress,uSolidRange.x);')
s=s.replace('if(fields.z>.5)solidColor=chapterPalette(0.);','if(fields.z>.5)solidColor=esPalette(0.,uSolidRange.x);')
while '#ifdef GEL_ATLAS' in s:
 i=s.index('#ifdef GEL_ATLAS');j=s.index('#endif',i)+len('#endif');s=s[:i]+s[j:]
s=s.replace('#define GEL_ATLAS 1','')
import numpy as np
end=json.loads((w/'poses.json').read_text('utf8'))[-1]
eye=np.array(end['q']);fw=np.array(end['aim'])-eye;dist=np.linalg.norm(fw);fw/=dist;rr=np.cross(fw,end['up']);rr/=np.linalg.norm(rr);uu=np.cross(rr,fw)
G=lambda v:'vec3('+','.join(f'{n:.10f}' for n in v)+')'
focal=.5/np.tan(np.deg2rad(end['fov'])/2)
# Divide homogeneous surface coordinates at the physical fragment hit.
# Depth of relief produces a bounded parallax, expressed in output pixels.
surface=f"""vec3 reference=mix(attr.xyz,point.xyz,smoothstep(.475,.493,uRimTime.x));
 vec3 d=reference-{G(eye)};
 float depth=dot(d,{G(fw)});
 vec2 uv=vec2(.5)+vec2(1.,-1.777777778)*{focal:.10f}*vec2(dot(d,{G(rr)}),dot(d,{G(uu)}))/depth;
 float relief=tanh(3.0*(depth-{dist:.9f}));
 uv+=vec2(.0042,-.0076)*relief;"""
s=s.replace('vec2 uv=attr.xy;',surface)
m=json.loads((w/'manifest.json').read_text('utf8'))['physics']['mouths'][1]
# Give the title finite depth around the main cut. Folds and detached pieces
# well in front of this layer keep their measured stress and occlude it.
s=s.replace('stress=mix(stress,uSolidRange.x,weight);',f"""
    float radial=dot(reference-{G(m['center'])},{G(-np.asarray(m['basis'][0]))});
    weight*=smoothstep(1.84,1.92,radial);
    stress=mix(stress,uSolidRange.x,weight);""")
s=s.replace('window.gelMounted?shotCfg.mouths[owner]:null','window.gelMounted?window.staticVisual[owner]:null')
i=s.rindex('window.beginCompound=');j=s.index('syncParameters();syncCameraUI();initialize();',i)
js=(old/'shot.js').read_text('utf-8-sig').replace("'cutfaces/'","'mesh-title/'")
js=js.replace('let active=false;',"""let active=false,lastPose=-1;
 window.staticVisual=shotCfg.mouths.map((m,j)=>({...m,basis:poses[37].bases[j]}));""")
js=js.replace("if(k>=193&&!active&&!window.cleanPlate){","""if(!active && (!lastPose || lastPose!==Math.min(k,37)) && (k<193||window.cleanPlate)){
     const key=Math.min(k,37),ms=shotCfg.mouths.map((m,j)=>({...m,basis:poses[key].bases[j]}));
     setScene({...shotCfg,params:{R:2,a:p.a,h:2*p.a/Math.PI},mouths:ms});lastPose=key;
   }
   if(k>=193&&!active&&!window.cleanPlate){""").replace("(!lastPose || lastPose!==Math.min(k,37))","lastPose!==Math.min(k,37)")
s=s[:i]+js+'\n'+s[j:];(w/'shot.html').write_text(s,'utf8')
r=(old/'render.cjs').read_text('utf8').replace('18714','18715').replace('range(0,518)','range(0,541)');(w/'render.cjs').write_text(r,'utf8')
f=(old/'film.py').read_text('utf8');f=f[:f.index('def legend():')]+f[f.index('def overlay('):]
f=f.replace('第七节_凝胶法向切断与断面应力标题','第七节_凝胶断面推进与应力标题').replace('min(k,517)','min(k,540)').replace('k<=517','k<=540')
a=f.index(' if k<49:');b=f.index(' if 193<=',a)
f=f[:a]+''' if k<76:
    low=cv2.resize(im,(960,540),interpolation=cv2.INTER_AREA)
    blur_amount=1-ease((k-37)/39)
    if blur_amount>0:
       blur=cv2.GaussianBlur(low,(0,0),max(.1,6.*blur_amount),borderType=cv2.BORDER_REPLICATE)
       blurred=cv2.resize(blur,(W,H),interpolation=cv2.INTER_CUBIC)
       im=blend(im,blurred,min(1,3*blur_amount))
    cards=1-ease(k/54)
    if cards>0:
       covered=im.copy();overlay(covered,prev.foreground,0,0,1)
       prev.glyph_painter(covered,425,1,prev.center);im=blend(im,covered,cards)
'''+f[b:]
f=f.replace(' if k>193:overlay(im,bar,49,39,ease((k-193)/30))\n','')
(w/'film.py').write_text(f,'utf8')
rel=(old/'relink.jsx').read_text('utf8').replace('chapter-seven-gel-title','chapter-seven-rim-close').replace('before-camera-match.prproj','before.prproj');(w/'relink.jsx').write_text(rel,'utf8')
(w/'edits.json').write_text(json.dumps([[107826,108551,'第七节_凝胶法向切断与断面应力标题.mp4','第七节_凝胶断面推进与应力标题.mp4']],ensure_ascii=False),'utf8')
(w/'program').mkdir(exist_ok=True)
(w/'proof.jsx').write_text((old/'proof.jsx').read_text('utf8').replace('chapter-seven-gel-title','chapter-seven-rim-close'),'utf8')
