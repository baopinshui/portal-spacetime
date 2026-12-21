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
  const sourceFrame=[0.0,2.993353,6.006108,9.038099,12.089164,15.159137,18.247855,21.355155,24.480871,27.62484,30.786897,33.966879,37.164622,40.379961,43.612732,46.862772,50.129917,53.414001,56.714862,60.032334,63.366255,66.71646,70.082785,73.465065,76.863138,80.276838,83.706002,87.150465,90.610064,94.084635,97.574013,101.078034,104.596535,108.129351,111.676318,115.237272,118.812049,122.400486,126.002417,129.617679,133.246108,136.88754,140.54181,144.208755,147.88821,151.580013,155.283997,159.0,162.755791,166.576682,170.458822,174.398361,178.391447,182.434231,186.52286,190.653484,194.822253,199.025315,203.258821,207.518918,211.801756,216.103485,220.420253,224.74821,229.083506,233.422288,237.760706,242.094911,246.42105,250.735272,255.033728,259.312567,263.567937,267.795987,271.992868,276.154728,280.277716,284.357981,288.391674,292.374942,296.303935,300.174803,303.983694,307.726758,311.400143,315.0,318.54833,322.069631,325.563793,329.030709,332.47027,335.882367,339.266892,342.623736,345.95279,349.253946,352.527096,355.77213,358.988941,362.17742,365.337457,368.468945,371.571775,374.645839,377.691027,380.707232,383.694344,386.652255,389.580858,392.480042,395.349699,398.189721,401.0,403.818925,406.675158,409.554,412.440752,415.320713,418.179185,421.001468,423.772862,426.478668,429.104187,431.634718,434.055562,436.35202,438.509393,440.51298,442.348082,444.0,445.52386,446.985232,448.385085,449.724387,451.004105,452.225208,453.388662,454.495436,455.546498,456.542816,457.485357,458.37509,459.212981,460.0,460.735503,461.422138,462.065813,462.672433,463.247905,463.798135,464.329029,464.846493,465.356434,465.864757,466.377369,466.900176,467.439084,468.0,468.576323,469.157145,469.74191,470.330061,470.921043,471.514297,472.109269,472.705402,473.302139,473.898924,474.495201,475.090413,475.684003,476.275416,476.864096,477.449484,478.031027,478.608166,479.180345,479.747009,480.3076,480.861563,481.408341,481.947377,482.478116,483.0,483.512832,484.017165,484.513567,485.002609,485.484861,485.960891,486.431269,486.896564,487.357347,487.814187,488.267653,488.718315,489.166743,489.613505,490.059172,490.504313,490.949497,491.395295,491.842275,492.291007,492.742061,493.196007,493.653413,494.11485,494.580886,495.052092,495.529036,496.01229,496.502421,497.0,497.491186,497.96531,498.427699,498.883679,499.338578,499.797723,500.26644,500.750056,501.253898,501.783293,502.343567,502.940048,503.578063,504.262938,505.0,505.813721,506.722178,507.721107,508.806245,509.973327,511.218088,512.536266,513.923595,515.375812,516.888652,518.457852,520.079147,521.748274,523.460968,525.212964,527.0,528.872481,530.878627,533.010896,535.261743,537.623624,540.088998,542.650319,545.300045,548.030633,550.834538,553.704217,556.632127,559.610725,562.632466,565.689807,568.775206,571.881118,575.0,578.175569,581.452835,584.826194,588.290043,591.838778,595.466795,599.168492,602.938263,606.770507,610.659619,614.599995,618.586033,622.612128,626.672676,630.762075,634.874721,639.00501,643.147338,647.296102,651.445698,655.590523,659.724973,663.843445,667.940334,672.010038,676.046953,680.045475,684.0,687.947765,691.927969,695.937952,699.975052,704.036609,708.119963,712.222454,716.341421,720.474203,724.618141,728.770574,732.928841,737.090282,741.252237,745.412045,749.567046,753.714579,757.851984,761.976601,766.085768,770.176827,774.247116,778.293974,782.314742,786.30676,790.267365,794.193899,798.083701,801.93411,805.742467,809.506109,813.222378,816.888613,820.502153,824.060337,827.560507,831.0,834.400821,837.786536,841.156829,844.511383,847.849882,851.172009,854.477448,857.765883,861.036997,864.290474,867.525997,870.74325,873.941917,877.121681,880.282225,883.423234,886.54439,889.645379,892.725882,895.785584,898.824168,901.841318,904.836717,907.81005,910.760999,913.689248,916.594481,919.476381,922.334632,925.168918,927.978922,930.764328,933.524819,936.260079,938.969792,941.65364,944.311308,946.94248,949.546838,952.124067,954.67385,957.19587,959.689812,962.155358,964.592193,967.0];
  function follow(s,side,n){
    const rec=shape(s.state,side,s.coordinateTime);
    // One azimuth, one lens. The eye follows the same side of the paper from
    // the establishing view and crosses the clear slot immediately behind the observer.
    const phase=Math.max(503,n);
    const approach=smooth((phase-503)/140),departure=smooth((phase-746)/130);
    const wide=1-approach+departure;
    const span=2.46+3.8*wide;
    const aim=[.66-.32*wide,.145+.46*(rec[1]-.18),-rec[2]*.55];
    const azimuth=.089;
    const inclination=(27+17*wide)*(1-2*smooth((phase-621)/146))*Math.PI/180;
    const eye=[aim[0]-span*Math.cos(azimuth),aim[1]-span*Math.sin(azimuth),aim[2]+span*Math.tan(inclination)];
    if(Math.abs(eye[2])<.14 && (Math.abs(eye[0])>R-.10||Math.abs(eye[1])>a-h-.035))throw Error('Camera is outside slot '+n+': '+eye);
    window.poseRecord={n,eye,aim,inc:inclination,chart:s.state.chart};
    return {eye:world(eye),target:world(aim),fov:62};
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
        sample=replay.sample(sourceFrame[n-503]/60);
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
      desk.followCamera=pose;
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
