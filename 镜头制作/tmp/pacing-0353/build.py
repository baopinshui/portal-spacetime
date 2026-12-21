from pathlib import Path
import shutil
root=Path('tmp/pacing-0353')
for shot,source in [('orbit',Path('tmp/metric-orbit')),('observers',Path('tmp/paper-grid/observers'))]:
    dest=root/shot
    dest.mkdir(exist_ok=True)
    shutil.copyfile(source/'desk.html',dest/'desk.html')
    scene=(source/'scene.js').read_text(encoding='utf-8-sig')
    orbit=shot=='orbit'
    begin=scene.index('   const az=',scene.index('window.drawNext='))
    end=scene.index('   const fw=' if orbit else '   const start=',begin)
    scene=scene[:begin]+'''   const orbitFrame=OFFSET;
   const az=(143+21*travel(0,790,orbitFrame,.16))*rad;
   const wide=shot(polar(wideAim,az,35*rad,6.25),wideAim,39);
   const slide=.09*(orbitFrame-667)/540;
   const eye=model([-.63+slide,1.90,1.52],lift),aim=model([.03,-.60,.12],lift);
   const inside=shot(eye,aim,48);
   const cam=blend(wide,inside,ease(505,729,orbitFrame));
'''.replace('OFFSET','k' if orbit else '667+k')+scene[end:]
    if not orbit:
        for old,new in [('(463-start)','(508-start)'),('ease(40,126,k)','ease(0,63,k)'),('ease(118,138,k)','ease(63,85,k)'),('ease(248,264,k)','ease(244,264,k)'),('(k-118)/82','(k-63)/108'),('.09*118/464','.09*63/540')]:
            assert old in scene
            scene=scene.replace(old,new)
    (dest/'scene.js').write_text(scene,encoding='utf-8')
    render=Path('tmp/paper-grid/observers/render.cjs').read_text(encoding='utf-8')
    render=render.replace('const check=',("await ev('loadLabels('+fs.readFileSync(path.join(dir,'../../metric-time/labels.json'),'utf8')+')');\n" if orbit else '')+'const check=')
    render=render.replace('Array.from({length:464},(_,i)=>i+(0))','check?'+('[271,505,600,640,666]' if orbit else '[0,63,151,264,390,508,540]')+':Array.from({length:'+('396' if orbit else '541')+'},(_,i)=>i+'+('271' if orbit else '0')+')')
    (dest/'render.cjs').write_text(render,encoding='utf-8')
