from pathlib import Path
import re
d=Path('tmp/metric-orbit');prev=Path('tmp/metric-time');src=Path('tmp/induced-metric')
h=(src/'desk.html').read_text(encoding='utf8').replace('if(kind==2 && gridStrength>0.){','if(kind==2 && gridStrength>0. && chartU>=-1.52 && chartU<=3.04){')
(d/'desk.html').write_text(h,encoding='utf8')
s=(prev/'base.js').read_text(encoding='utf8')
s=s[:s.index(' window.drawNext=k=>')]
s=s.replace('function notes(P,k){','function notes(P,visibility,detail,rise){')
s=s.replace('ctx.globalAlpha=ease(291,327,k);','ctx.globalAlpha=visibility;').replace('ctx.globalAlpha=ease(329,364,k);','ctx.globalAlpha=visibility;').replace('ctx.globalAlpha=ease(346,382,k);','ctx.globalAlpha=visibility;')
for lo,hi in [(362,398),(375,410),(383,422)]:s=s.replace(f'ctx.globalAlpha=ease({lo},{hi},k);','ctx.globalAlpha=detail;')
s=s.replace("cyl(.42,1.35),green","cyl(.42,1.35+.16*rise),green").replace("cap(.54,1.48),red","cap(.54,1.48+.045*rise),red")
s+='''
 // Compose the typeset fragments on the same baselines as the preceding cut.
 function segment(im,l,r,x,y){ctx.save();ctx.shadowColor='rgba(13,20,21,.96)';ctx.shadowBlur=5;ctx.drawImage(im,l,0,r-l,im.height,x,y,r-l,im.height);ctx.restore();}
 function metric(oldKey,newKey,x,y){
   const old=labels[oldKey],fresh=labels[newKey];
   segment(fresh,0,70,x,y);segment(old,88,126,x+75,y);
   segment(old,130,old.width,x+337,y);segment(fresh,122,334,x+122,y);
 }
 const closeAim=model([-.48,-.63,.045],lift);
 const close=shot(add(closeAim,mul(unit([1.03,.89,.45]),2.98)),closeAim,36);
 const wideAim=model([.05,.13,.12],lift);
 window.drawNext=k=>{
   const pull=ease(5,233,k),restore=ease(57,182,k);
   const visibility=1-ease(642,666,k),detail=1-ease(12,90,k);
   // The moving wide pose is the destination of the pullback, so angular
   // velocity carries straight through the subtitle boundary.
   const az=(143+21*travel(0,790,k,.16))*rad;
   const wide=shot(polar(wideAim,az,35*rad,6.25),wideAim,39);
   const cam=blend(close,wide,pull);
   const fw=unit(sub(cam.target,cam.eye)),rr=unit([fw[1],-fw[0],0]);
   const vv=[rr[1]*fw[2],-rr[0]*fw[2],rr[0]*fw[1]-rr[1]*fw[0]];
   const P=p=>{const rel=sub(model(p,lift),cam.eye),sc=540/Math.tan(cam.fov*rad/2)/dot(fw,rel);return [960+sc*dot(rr,rel),540-sc*dot(vv,rel)];};
   const state={fold:1,lift,downward:true,cut:1,arc:1,sweep:1,guide:0,ink:0,softPaper:1,diagram:[1,0,1,0],relief:1,strokeFade:0,observer:[0,0,0,1],gridStrength:visibility};
   window.showPaper=true;window.filmCamera=cam;window.paperState=state;
   function pass(focus,alpha){
     state.focusOnly=focus;ctx.globalAlpha=alpha;ctx.drawImage(portalEmbedding.renderFrame(0,1920,1080),0,0);
   }
   if(restore<1)pass(true,1);
   if(restore>0)pass(false,restore);
   if(visibility>0){
     // The desk stationery crosses behind the white equations during the orbit.
     ctx.globalAlpha=pull*visibility;
     const shade=ctx.createLinearGradient(0,0,0,385);
     shade.addColorStop(0,'rgba(10,15,17,.34)');shade.addColorStop(.63,'rgba(10,15,17,.29)');shade.addColorStop(1,'rgba(10,15,17,0)');
     ctx.fillStyle=shade;ctx.fillRect(0,0,1920,385);
     notes(P,visibility,detail,pull);
     ctx.globalAlpha=visibility;
     metric('cyl','newcyl',65,267-labels.cyl.height/2);
     metric('cap1','newcap',1370,205-labels.cap1.height/2);
     segment(labels.cap2,0,labels.cap2.width,1370,262-labels.cap2.height/2);
   }
   ctx.globalAlpha=1;return composite;
 };
})();
'''
(d/'scene.js').write_text(s,encoding='utf8')
r=(src/'render.cjs').read_text(encoding='utf8').replace("path.join(dir,'labels.json')","path.join(dir,'../metric-time/labels.json')").replace('length:543','length:667').replace('[0,40,95,160,228,300,350,425,542]','[0,62,120,220,271,467,666]')
(d/'render.cjs').write_text(r,encoding='utf8')
name='第一节_完整曲面与超静态度规环绕.mp4'
r=(prev/'place.jsx').read_text(encoding='utf-8-sig').replace('13068,end=13715','13715,end=14382').replace('第一节_给度规加入均匀时间.mp4',name).replace('诱导度规_中平面标注','均匀时间_基线修正')
(d/'place.jsx').write_text(r,encoding='utf-8-sig')
r=(prev/'encode.py').read_text(encoding='utf-8-sig').replace('tmp/metric-time','tmp/metric-orbit').replace('647','667').replace('646','666').replace('第一节_给度规加入均匀时间.mp4',name)
(d/'encode.py').write_text(r,encoding='utf8')
r=(prev/'proof.jsx').read_text(encoding='utf-8-sig').replace('tmp/metric-time/pr','tmp/metric-orbit/pr');r=re.sub(r'var frames=\[.*?\]','var frames=[13714,13715,13825,13985,13986,14182,14381]',r)
(d/'proof.jsx').write_text(r,encoding='utf-8-sig')
