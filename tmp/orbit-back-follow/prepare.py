from pathlib import Path
old=Path('tmp/orbit-live-split');d=Path('tmp/orbit-back-follow')
def read(name):return (old/name).read_text('utf-8-sig')
def put(name,s): (d/name).write_text(s,'utf8')
s=read('orbit.js')
s=s.replace('line.push([...p,j*.025,st.chart]);','line.push([...p,j*.025,st.chart,m]);')
s=s.replace('          m=norm(0)<norm(1)?0:1;', '''          const nextSide=norm(0)<norm(1)?0:1;
          if(h===0 && nextSide!==m){
            const hit=g.intersectMouth(m,st.q,k.slice(1),.025);
            if(!hit)throw Error('Missing zero-length seam intersection');
            const edge=g.gluingVector(m,hit.p,true);
            const dist=j*.025+hit.t;
            if(hit.t>1e-8)line.push([edge[0],edge[2],0,0,0,m?1:-1,dist,0,m]);
            if(.025-hit.t>1e-8)line.push([edge[0],edge[2],0,0,0,nextSide?1:-1,dist,0,nextSide]);
          }
          m=nextSide;''')
s=s.replace('const front=rays[7][1].slice(0,3).map((v,j)=>v-receiver[j]);','const heading=g.gluingVector(s.side,g.localVector(s.side,s.E[2].slice(1)),true);\n    const front=[heading[0],heading[2],0];')
a=s.index('    desk.followCamera=');b=s.index('    desk.markOpacity',a) if '    desk.markOpacity' in s[a:] else s.index('desk.markOpacity',a)
s=s[:a]+'''    // In the drawing plane, the straight seam is at y=a and the open slot is
    // -a<y<a. Move the spectator through its interior as the marker changes sheet.
    const halfLap=join+(frames-1-join)*(.06+.88*((Math.PI-first)/(2*Math.PI)));
    const approach=ease((n-381)/155);
    const phase=Math.max(-1,Math.min(1,(n-halfLap)/98));
    const drop=-Math.sin(phase*Math.PI*.5);
    const distanceFromSeam=drop*drop;
    const closeEye=[rec[0]-1.60-1.9*distanceFromSeam,
      .02+distanceFromSeam*(rec[1]-.55),drop*(2.4+.65*distanceFromSeam)];
    const nearAim=[rec[0]+.18,rec[1]+.10,0];
    const eyeOnPaper=eye.map((v,i)=>mix(v,closeEye[i],approach));
    const lookAt=aim.map((v,i)=>mix(v,nearAim[i],approach));
    if(Math.abs(eyeOnPaper[2])<.18 && (Math.abs(eyeOnPaper[1])>a-.12 || Math.abs(eyeOnPaper[0])>R-.06))throw Error('Eye crossing outside slot');
    desk.followCamera={eye:world(eyeOnPaper),target:world(lookAt),fov:62};
    desk.eyeOnPaper=eyeOnPaper;
    desk.flowTime=(3580+n)/60;
    desk.activeSide=eyeOnPaper[2]>=0?0:1;
    if(h===0 && desk.activeSide!==side)throw Error('Monitor and receiver sheet mismatch');
    '''+s[b:]
s=s.replace('side,rad,clearance','side,eyeOnPaper,rayAudit:desk.rayAudit,rad,clearance')
put('orbit.js',s)
s=read('desk.js')
s=s.replace('function emit(p,delta,color,dist,accent=0){','function emit(p,delta,color,dist,accent=0){').replace('norm[0]*.86+norm[1]*.36+norm[2]*1.78<0', 'norm.reduce((sum,v,k)=>sum+v*(window.eyeOnPaper[k]-p[k]),0)<0')
i=s.index('    ribbon(line,');j=s.index('\n  if(window.pointOpacity',i)
s=s[:i]+'''    // Keep discontinuous visible runs separate. At zero thickness the depth
    // buffer cannot distinguish the two sheets at the same world position.
    let run=[];
    function paint(){
      if(run.length<2){run=[];return;}
      if(h===0 && run.some(p=>p[8]!==window.activeSide))throw Error('Back sheet in front pass');
      ribbon(run,.014*(1-.77*quiet),ink);
      for(const dist of [1.05+(i%3)*.17,2.55+(i%3)*.16,4.6]){
        const j=run.findIndex(p=>p[6]>=dist);
        if(j<=0 || j===run.length-1)continue;
        const p=run[j],dir=unit(vec(run[j-1].slice(0,3),run[j+1].slice(0,3))),axis=unit(cross(dir,p.slice(3,6)));
        for(const [u,v] of [[.083,0],[-.056,.040],[-.056,-.040]])emit(p,axis.map((z,k)=>z*v+dir[k]*u),ink,-99);
      }
      window.rayAudit.drawn+=run.length;
      run=[];
    }
    for(const p of line){
      const visible=h===0?p[8]===window.activeSide:p[7]!==0||(window.eyeOnPaper[2]-p[2])*p[5]>=0;
      if(visible)run.push(p);
      else{paint();window.rayAudit.hidden++;}
    }
    paint();
  }'''+s[j:]
s=s.replace('  const quiet=','  window.rayAudit={drawn:0,hidden:0};\n  const quiet=')
put('desk.js',s)
# The front leaf is selected by the spectator's actual side, for both colour and shadow passes.
s=read('desk.html').replace('const shadowKey=[next,isolated','gl.uniform1i(U.receiverSheet,window.activeSide||0);\n    const shadowKey=[next,window.activeSide,isolated')
put('desk.html',s)
s=read('render.cjs');i=s.index('check?[');j=s.index(']:Array',i)
s=s[:i]+'check?[0,150,204,205,320,400,465,510,540,560,572,578,579,580,581,589,602,621,650,700,758'+s[j:]
put('render.cjs',s)
for name in ['frames.jsx','check-installed.py','qa.py']:
 put(name,read(name).replace('orbit-live-split','orbit-back-follow'))
s=read('replace.jsx').replace('第二节_厚门框零内长_连续变参分屏.mp4','第二节_厚门框零内长_分面跟拍.mp4').replace('第二节_厚门框零内长_等半径环绕.mp4','第二节_厚门框零内长_连续变参分屏.mp4')
put('replace.jsx',s)
