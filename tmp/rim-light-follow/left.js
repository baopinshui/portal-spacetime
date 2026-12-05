window.startDiameter=(prev)=>{
  cancelAnimationFrame(raf);paused=true;studioExportSize=[1920,1080];resize();
  const C=PortalStudioCore,g=geometry,prior=prev.timeline.shots[0],tr=C.cameraTrack(prev.scene.camera,prior.camera,g,prior.duration),end=tr.end(),origin=g.localPoint(1,end.state.q,end.coordinateTime);
  const B=1, a=g.a,h=g.h,R=g.R,smooth=(v)=>C.ease(C.clamp(v,0,1));
  const start=end.coordinateTime;
  const forward=g.worldVector(B,[0,0,-1]),up=g.worldVector(B,[0,1,0]);
  const shape=(st,side,t)=>{
    if(st.chart===0){
      const local=g.gluingVector(side,g.localPoint(side,st.q,t),true);
      if(Math.abs(local[1])>1e-7)throw Error('Ray left horizontal plane');
      return [local[0],local[2],side?h:-h,0,0,side?1:-1];
    }
    if(st.chart<=2){
      const [x,y,s]=st.q,d=st.chart===1?1:-1;
      if(Math.abs(y)>1e-7)throw Error('Throat left plane');
      const theta=s/h;
      return [x,d*g.bAt(s),h*Math.sin(theta),0,-d*Math.cos(theta),Math.sin(theta)];
    }
    const [s,beta,phi]=g.canonical(st).q,theta=s/h,b=g.bAt(s),sign=Math.cos(phi)>=0?1:-1;
    if(Math.abs(Math.sin(phi))>1e-7)throw Error('Rim left plane');
    return [sign*(R+b*Math.cos(beta)),b*Math.sin(beta),h*Math.sin(theta),-sign*Math.cos(beta)*Math.cos(theta),-Math.sin(beta)*Math.cos(theta),Math.sin(theta)];
  };
  const out=document.createElement('canvas');out.width=1920;out.height=1080;const ctx=out.getContext('2d');
  const begin=end.coordinateTime;
  const initial=structuredClone(prev.scene.camera);
  initial.state.q=g.worldPoint(0,[0,0,6.3],begin);
  initial.coordinateTime=begin+503/60;initial.properTime=initial.coordinateTime;
  const replay=C.cameraTrack(initial,prior.camera,g,prior.duration);
  const from=end.state.q,to=initial.state.q;
  const clock=[0.0, 4.3478, 8.69577, 13.0439, 17.3922, 21.74066, 26.08928, 30.43807, 34.78702, 39.13613, 43.4854, 47.83483, 52.18442, 56.53417, 60.88408, 65.23414, 69.58435, 73.93472, 78.28525, 82.63593, 86.98676, 91.33774, 95.68887, 100.04016, 104.39159, 108.74317, 113.0949, 117.44677, 121.79879, 126.15096, 130.50327, 134.85573, 139.20832, 143.56106, 147.91394, 152.26696, 156.62013, 160.97343, 165.32686, 169.68044, 174.03415, 178.388, 182.74198, 187.0961, 191.45035, 195.80473, 200.15924, 204.51389, 208.86866, 213.22357, 217.5786, 221.93376, 226.28905, 230.64446, 235.0, 239.38589, 243.82919, 248.32512, 252.86892, 257.45582, 262.08104, 266.73982, 271.42738, 276.13897, 280.86981, 285.61513, 290.37016, 295.13013, 299.89027, 304.64582, 309.392, 314.12405, 318.83719, 323.52666, 328.18769, 332.81551, 337.40534, 341.95243, 346.45199, 350.89927, 355.28948, 359.61787, 363.87967, 368.07009, 372.18439, 376.21777, 380.16549, 384.02276, 387.78482, 391.44689, 395.00422, 398.45203, 401.78554, 405.0, 408.13978, 411.2496, 414.32524, 417.36243, 420.35693, 423.3045, 426.2009, 429.04188, 431.82319, 434.5406, 437.18985, 439.7667, 442.2669, 444.68622, 447.02041, 449.26521, 451.41639, 453.46971, 455.42091, 457.26576, 459.0, 460.63313, 462.18233, 463.65485, 465.05796, 466.39895, 467.68506, 468.92358, 470.12176, 471.28689, 472.42622, 473.54703, 474.65658, 475.76215, 476.87099, 477.99039, 479.1276, 480.2899, 481.48455, 482.71883, 484.0, 485.29259, 486.56021, 487.80875, 489.04411, 490.27217, 491.49885, 492.73001, 493.97157, 495.22942, 496.50944, 497.81753, 499.15958, 500.54149, 501.96915, 503.44846, 504.98531, 506.58558, 508.25518, 510.0, 511.82899, 513.74561, 515.74756, 517.83251, 519.99813, 522.24211, 524.56211, 526.95583, 529.42094, 531.95511, 534.55602, 537.22136, 539.94879, 542.73601, 545.58068, 548.48048, 551.43309, 554.4362, 557.48747, 560.58458, 563.72522, 566.90706, 570.12778, 573.38506, 576.67657, 580.0, 583.40992, 586.95854, 590.63996, 594.4483, 598.37766, 602.42215, 606.57588, 610.83295, 615.18749, 619.63358, 624.16536, 628.77691, 633.46235, 638.21579, 643.03134, 647.9031, 652.82519, 657.79171, 662.79677, 667.83448, 672.89895, 677.98429, 683.0846, 688.19399, 693.30658, 698.41646, 703.51776, 708.60457, 713.67101, 718.71118, 723.71919, 728.68916, 733.61518, 738.49138, 743.31185, 748.0707, 752.76205, 757.38, 761.91867, 766.37215, 770.73456, 775.0, 779.2087, 783.40471, 787.58787, 791.75805, 795.9151, 800.05886, 804.18919, 808.30594, 812.40897, 816.49813, 820.57327, 824.63424, 828.6809, 832.7131, 836.7307, 840.73354, 844.72147, 848.69436, 852.65205, 856.5944, 860.52126, 864.43248, 868.32791, 872.20741, 876.07084, 879.91803, 883.74886, 887.56316, 891.36079, 895.14161, 898.90546, 902.65221, 906.3817, 910.09378, 913.78831, 917.46514, 921.12413, 924.76512, 928.38798, 931.99254, 935.57868, 939.14622, 942.69504, 946.22499, 949.73591, 953.22766, 956.70009, 960.15305, 963.58641, 967.0];
  const blend=(a,b,u)=>a.map((x,i)=>x+(b[i]-x)*u);
  const closest=(p,t)=>Math.hypot(...g.localPoint(0,p,t))<Math.hypot(...g.localPoint(1,p,t))?0:1;
  function trace(s,side){
    const receiver=shape(s.state,side,s.coordinateTime);
    const rays=[];
    for(let i=0;i<15;i++){
      const focus=smooth((2.6-receiver[1])/1.9);
      const degrees=[-47,-39,-30,-21,-12,-5,-1.45,0,1.45,5,12,21,30,39,47];
      const angle=((i-7)*47/7*(1-focus)+degrees[i]*focus)*Math.PI/180;
      let st=s.state,t=s.coordinateTime,m=side,k=[-1,...s.E[2].slice(1).map((x,j)=>Math.cos(angle)*x+Math.sin(angle)*s.E[0][j+1])];
      const line=[];
      for(let j=0;j<=440;j++){
        if(st.pair&&st.chart!==0)break;
        const p=shape(st,m,t);
        if(Math.abs(p[0])>3.45||p[1]<-4.35||p[1]>6.84)break;
        line.push([...p,j*.025,st.chart]);
        const next=g.advance4(st,t,k,.025);
        if(!next.ok)break;
        if(next.state.chart===0&&st.chart!==0)m=closest(next.state.q,next.time);
        st=next.state;t=next.time;k=next.k;
      }
      rays.push(line);
    }
    const d=rays[7][1];
    const front=d.slice(0,3).map((v,j)=>v-receiver[j]);
    return {rays,receiver,front,a,h,R};
  }
  // Same affine map as the folded-paper vertex shader, after reversing its z coordinate.
  const scale=.34/a,midZ=-.35+.68*(.35+.5*(.045-.4+.045+23.7));
  const world=p=>[1-scale*p[0],16.36-scale*p[1],midZ+scale*p[2]];
  function follow(s,side,n){
    const rec=shape(s.state,side,s.coordinateTime);
    const distance=s.state.chart===0?(side?-1:1)*(rec[1]-a+g.L):-s.state.q[2];
    const abs=Math.abs(distance),u=1-Math.exp(-distance*distance/8);
    // The lens traverses the clear central slot, beside the triangle on its wall.
    const eye=[1.12+5.20*u,.68*(Math.hypot(distance,.45)-.45)-.092*(1-u),5.25*Math.tanh(distance/2.0)];
    const entry=smooth((n-512)/121), exit=smooth((n-734)/105);
    const weight=entry*(1-exit);
    // Track from behind the observer, delaying the lens crossing so the turn
    // on the far toroidal rim stays visible from above, then emerge below.
    const lift=2.15*Math.tanh((distance+.16)/.32);
    const shoulder=[-1.78-.24*u,-.06-.24*lift*lift,lift];
    const lookAhead=[1.03,rec[1]-.10,-rec[2]];
    const position=blend(eye,shoulder,weight);
    position[1]+=2.15*Math.sin(Math.PI*entry)*(1-exit)+1.45*Math.sin(Math.PI*exit);
    const aim=blend([rec[0],rec[1]-.48*abs*u,-rec[2]],lookAhead,weight);
    return {eye:world(position),target:world(aim),fov:(60+13*(1-u))*(1-weight)+64*weight};
  }
  const initialView=replay.sample(0);
  window.rayPanel=trace(initialView,0);
  const eye1=[from[0]-5.2,from[1]+5.5,from[2]-1.2],eye2=[to[0]-12,to[1]+4.8,to[2]+2.6];
  const aim0=from.map((v,i)=>v+forward[i]*origin[2]),aim1=g.worldPoint(0,[0,0,0],begin);
  function bezier(p0,p1,p2,p3,u){
    return blend(blend(blend(p0,p1,u),blend(p1,p2,u),u),blend(blend(p1,p2,u),blend(p2,p3,u),u),u);
  }
  window.diameterFrame=n=>{
    const desk=rayDesk.contentWindow;
    const inReplay=n>=503;
    const reveal=smooth((n-212)/142);
    const width=Math.round(1920-960*reveal);
    let sample=initialView, side=0;
    if(n<178){
      const u=smooth(n/178);
      const eye=bezier(from,eye1,eye2,to,u);
      const aim=blend(aim0,aim1,u);
      const line=aim.map((v,i)=>v-eye[i]),distance=Math.hypot(...line);
      camera.reset({chart:0,pair:0,q:eye},line.map(x=>x/distance),up);
    }else{
      if(inReplay){
        const idx=(n-503)*271/373,k=Math.floor(idx);
        const src=clock[k]+(clock[Math.min(k+1,271)]-clock[k])*(idx-k);
        sample=replay.sample(src/60);
        side=sample.state.chart===0?closest(sample.state.q,sample.coordinateTime):0;
      }
      C.install(camera,sample);
    }
    if(!inReplay){camera.coordinateTime=begin+n/60;camera.properTime=end.properTime+n/60;}
    settings.fov=110-13*reveal;
    draw({rect:[0,0,width,1080],origin:[0,0],size:[width,1080]},true);
    ctx.drawImage(canvas,0,0,width,1080,0,0,width,1080);
    if(width<1920){
      const dat=inReplay?trace(sample,side):window.rayPanel;
      const pose=follow(sample,side,n);
      const settle=smooth((n-212)/245);
      const wide=pose.eye.map((v,i)=>pose.target[i]+(v-pose.target[i])*1.16);
      wide[2]+=1.1;
      desk.followCamera={eye:blend(wide,pose.eye,settle),target:pose.target,fov:pose.fov};
      desk.flowTime=(503+n)/60;
      desk.markOpacity=smooth((n-284)/87);
      if(inReplay)desk.setRayGeometry(dat);
      const panel=desk.paintDiameter((503+n)/60);
      ctx.drawImage(panel,width,0);ctx.fillStyle='rgba(245,245,240,'+reveal+')';ctx.fillRect(width-2,0,4,1080);
    }
    return out.toDataURL('image/jpeg',.975).split(',')[1];
  };
  return {duration:877,returnEnds:178,revealAt:212,replayAt:503};
};
