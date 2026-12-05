from pathlib import Path
d=Path('tmp/time-machine-close-return');p=d/'shot.js';s=p.read_text('utf8')
s=s.replace('behind=[0,.39,-2.4],finalFov=56','behind=[0,.41,-2.55],finalFov=61')
s=s.replace('[90,1.83],[134,1.67],[183,1.54],[251,.98],[325,.42],[386,.39]','[90,2.16],[134,2.10],[183,1.94],[251,1.20],[325,.48],[386,.41]').replace('[134,-.08],[183,-.72],[251,-1.79],[325,-2.37],[386,-2.40]','[134,-.08],[183,-.84],[251,-1.93],[325,-2.48],[386,-2.55]')
s=s.replace('const wide=ramp(k,369,452),','const wide=0,').replace('wrap(end-edge0)*ramp(k,0,305)','(wrap(end-edge0)-2*Math.PI)*ramp(k,0,305)').replace('[111,65],[185,63],[267,58]','[111,73],[185,71],[267,63]')
i=s.index(' const first=1982')
s=s[:i]+s[i:].replace('window.returnFrame=k=>{','window.returnFrame=k=>{\n   if(k>=join)return replay(k-cut);')
second=Path('tmp/time-machine-second-pass/shot.js').read_text('utf-8-sig')
second=second[:second.index(' const lastK=2206')]+"""
 const replayKeys=[[161,1548],[198,1585],[258,1688],[281,1713],[306,1760],[353,1882],[380,1970],[410,2040],[437,2206]];
 return k=>{
   const g=animation(replayKeys,k),s=animation(times,g),t=s<=enter?s:s>=sout?exit+(s-sout)/.6:mix(enter,exit,(s-enter)/(sout-enter));
   const p=s<330?pose(parked,add(parked,initialDir),s):follower(g,s);
   view(p,61+24*ramp(k,235,345),0,1920);
   ctx.drawImage(canvas,0,0);panel(1982,t/24,t*.6/24);
   return film.toDataURL('image/jpeg',.965).split(',')[1];
 };
};
"""
second=second.replace('window.startReturn=function','function prepareReplay').replace('parked=add(waiting,[.94,.52,-3.15]),initialDir=unit([-.17,-.09,1])','parked=add(waiting,[0,.41,-2.55]),initialDir=unit([0,-.41/2.55,1])')
s=s.replace(' const startS=animation(times,first)',' const replay=prepareReplay(source,setup);\n const startS=animation(times,first)')
p.write_text(second+'\n'+s,'utf8')
r=d/'render.cjs';r.write_text(r.read_text().replace('386,420,452','385,386,420,452,480,510,535,575,615,662').replace('length:453','length:663'),'utf8')
