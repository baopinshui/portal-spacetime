from pathlib import Path
base=Path('tmp/overhead-desk');d=Path('tmp/cone-dolly')
def read(n):return (base/n).read_text('utf-8-sig')
def write(n,s):(d/n).write_text(s,'utf8')
write('desk.js',read('desk.js'))
s=read('desk.html')
i=s.index('  // Peel back');j=s.index('  bool upper=',i)
s=s[:i]+s[j:]
s=s.replace('throatWidth,nearCut,opening','throatWidth,nearCut').replace('deskDrop opening pageFlip','deskDrop pageFlip').replace('gl.uniform1f(U.opening,window.opening||0);','').replace('window.opening,window.deskDrop','window.deskDrop')
s=s.replace('for(const side of [0,1])','for(const side of [1,0])').replace('gl.depthFunc(gl.LEQUAL);drawRays();','gl.depthFunc(gl.LEQUAL);if(side===1){gl.uniform1i(U.sheetPass,-1);drawRays();}')
write('desk.html',s)
s=read('patch.js').replace('const take=smooth(n,67,124);','const lift=smooth(n,111,183);')
s=s.replace('const m=1+8.8*take;','').replace('tip[0]-6.85*take+m*flat[0],tip[1]+m*flat[1],tip[2]+1.25*take+m*flat[2]','tip[0]+flat[0],tip[1]+flat[1],tip[2]+.34*lift+flat[2]')
s=s.replace('smooth(n,83,151)','smooth(n,95,163)').replace('ctx.shadowBlur=22;ctx.shadowOffsetX=10;ctx.shadowOffsetY=20','ctx.shadowBlur=12;ctx.shadowOffsetX=5;ctx.shadowOffsetY=7')
write('patch.js',s)
s=read('orbit.js')
lo=s.index('    const split=ease');hi=s.index('    const eyePaper=',lo)
s=s[:lo]+'''    // Reuse the previous shot's exact eye, aim, roll and lens at the cut.
    const rise=ease((n-17)/78),pan=ease(n/96);
    const coneTime=b<0?n:225-159*ease(Math.max(b,0)/82);
    const push=ease((n-66)/96)*(1-ease(Math.max(b,0)/89));
    const lift=ease((coneTime-111)/72);
    const settle=ease(Math.max(b,0)/89);
    drop=4.7*ease((n-63)/90);
    const oldEye=inWorld(seedEye),oldAim=inWorld(seedAim);
    const target=blend3(oldAim,topWorld([mix(-R,0,settle),0,mix(tip[2]+.34*lift,0,settle)]),pan);
    const d0=oldEye.map((v,i)=>v-oldAim[i]),r0=Math.hypot(...d0),az0=Math.atan2(d0[1],d0[0]),el0=Math.asin(d0[2]/r0);
    const el=mix(el0,1.10+.045*settle,rise),az=mix(az0,-1.23,ease((n-34)/82));
    const wideRange=mix(r0,11.8,ease(n/48))-1.3*settle;
    const range=Math.exp(mix(Math.log(wideRange),Math.log(.94),push));
    const eye=target.map((v,i)=>v+range*[Math.cos(el)*Math.cos(az),Math.cos(el)*Math.sin(az),Math.sin(el)][i]);
    desk.followCamera={eye,target,fov:mix(62,43,pan)};
    desk.pageFlip=pi;desk.deskDrop=drop;desk.nearCut=-10/.6;
    const veil=ease((b-29)/60);
    desk.variantMode=veil>0?2:3;desk.sheetOpacity=[1,mix(1,.21,veil)];
'''+s[hi:]
s=s.replace('if(n>66 && b<49)patch(ctx,b<0?n:225-159*ease((b-3)/45),desk.followCamera);','if(n>66 && b<82)patch(ctx,coneTime,desk.followCamera);')
s=s.replace('n,left,a,h,closure:', 'n,left,a,h,eye,target,range,veil,closure:')
write('orbit.js',s)
s=read('render.cjs').replace('[0,25,50,75,100,128,152,182,221,251,275,314,368,405,454,540,670,741]','[0,12,24,35,44,54,66,83,105,126,144,163,185,222,251,275,298,319,338,368,405,454,540,670,741]')
write('render.cjs',s)
write('relink.jsx',read('relink.jsx').replace('_桌面俯视.mp4','_连续俯拍.mp4').replace('_无角注.mp4','_桌面俯视.mp4'))
write('proof.jsx',read('proof.jsx').replace('overhead-desk','cone-dolly').replace('27056,27297,27402,27577','26835,26836,26880,26962,27056,27297,27402,27577'))
write('verify.py',read('verify.py').replace('overhead-desk','cone-dolly').replace('27056,27297,27402,27577','26836,26880,26962,27056,27297,27402,27577'))
write('review.py',read('review.py').replace('overhead-desk','cone-dolly').replace('len(files)>22','len(files)>28'))
