(function(root){
'use strict';
const {add,sub,mul,unit,dot}=root.PortalStudioCore;
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const tau=Math.PI*2;
const M={matte:0,desk:1,cloth:2,edges:3,metal:4,led:5,leaf:6,ceramic:7,coffee:8,print:9,wall:10,wood:11};
function build(g){
  const data=[],contacts=[],scale=Math.max(1,g.X/3.6),center=[0,g.Y+Math.PI*g.h/2,0];
  const right=unit([.08,-1.13,0]),away=[-right[1],right[0],0];
  function rotate(p){return [p[0]*right[0]+p[1]*away[0],p[0]*right[1]+p[1]*away[1],p[2]];}
  function scene(p){return add(center,mul(rotate(p),scale));}
  function vertex(p,n,uv,color,material){data.push(...scene(p),...rotate(n),...uv,...color,material);}
  const white=[1,1,1],black=[.085,.09,.09],bronze=[.57,.43,.26],silver=[.66,.66,.64],cream=[.81,.77,.675];
  const plain=[0,0];
  function tri(a,b,c,col,mat,uv=[plain,plain,plain]){
    const n=unit(cross(sub(b,a),sub(c,a)));[a,b,c].forEach((p,i)=>vertex(p,n,uv[i],col,mat));
  }
  function quad(a,b,c,d,col,mat){
    tri(a,b,c,col,mat);tri(a,c,d,col,mat);
  }
  // A rounded perimeter with bevelled edges and a separately addressable top.
  function slab(x,y,z,w,d,h,angle,color,material,r=.045,art=-1){
    const cs=Math.cos(angle),sn=Math.sin(angle),path=[];
    const at=(a,b,k)=>[x+cs*a-sn*b,y+sn*a+cs*b,z+k];
    const bevel=Math.min(.035,h*.22,r*.48);
    for(let k=0;k<4;k++)for(let j=0;j<=5;j++){
      const t=(k+j/5)*Math.PI/2,dx=Math.cos(t),dy=Math.sin(t);
      path.push([(k===0||k===3?1:-1)*(w/2-r)+r*dx,(k<2?1:-1)*(d/2-r)+r*dy,dx,dy]);
    }
    function atlas(u,v){return [((art%4)+.012+.976*u)/4,(Math.floor(art/4)+.012+.976*(1-v))/2];}
    for(let i=0;i<path.length;i++){
      const a=path[i],b=path[(i+1)%path.length];
      const loc=(p,inset,height)=>at(p[0]-inset*p[2],p[1]-inset*p[3],height);
      const a0=loc(a,0,bevel),b0=loc(b,0,bevel),a1=loc(a,0,h-bevel),b1=loc(b,0,h-bevel);
      const A=loc(a,bevel,h),B=loc(b,bevel,h);
      quad(loc(a,bevel,0),loc(b,bevel,0),b0,a0,color,material);
      quad(a0,b0,b1,a1,color,material);quad(a1,b1,B,A,color,material);
      for(const [p,u,v] of [[at(0,0,h),.5,.5],[A,.5+a[0]/w,.5+a[1]/d],[B,.5+b[0]/w,.5+b[1]/d]])
        vertex(p,[0,0,1],art>=0?atlas(u,v):[u,v],art>=0?white:color,art>=0?M.print:material);
      tri(at(0,0,0),loc(b,bevel,0),loc(a,bevel,0),color,material);
    }
  }
  function tube(a,b,r0,r1,col,mat=M.matte,segments=24,caps=true){
    const ab=sub(b,a),axis=unit(ab),side=unit(cross(axis,Math.abs(axis[2])>.8?[1,0,0]:[0,0,1])),up=cross(axis,side);
    const slope=(r0-r1)/Math.hypot(...ab);
    function sample(p,r,i){const t=tau*i/segments,n=add(mul(side,Math.cos(t)),mul(up,Math.sin(t)));
      return [add(p,mul(n,r)),unit(add(n,mul(axis,slope)))];}
    for(let i=0;i<segments;i++){
      const A=sample(a,r0,i),B=sample(a,r0,i+1),C=sample(b,r1,i+1),D=sample(b,r1,i);
      for(const [p,n] of [A,B,C,A,C,D])vertex(p,n,plain,col,mat);
      if(caps){for(const p of [a,B[0],A[0]])vertex(p,mul(axis,-1),plain,col,mat);
        for(const p of [b,D[0],C[0]])vertex(p,axis,plain,col,mat);}
    }
  }
  function lathe(x,y,profile,color,mat,segments=64){
    // Profile winding goes from the bottom outward, up and back into the vessel.
    for(let j=1;j<profile.length;j++){
      const [r0,z0]=profile[j-1],[r1,z1]=profile[j],dr=r1-r0,dz=z1-z0;
      const row=(r,z,i)=>{const c=Math.cos(tau*i/segments),s=Math.sin(tau*i/segments);
        return [[x+r*c,y+r*s,z],unit([dz*c,dz*s,-dr])];};
      for(let i=0;i<segments;i++){
        const A=row(r0,z0,i),B=row(r0,z0,i+1),C=row(r1,z1,i+1),D=row(r1,z1,i);
        for(const [p,n] of [A,B,C,A,C,D])vertex(p,n,plain,color,mat);
      }
    }
  }
  let seed=0x357281;
  function random(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
  const local=(x,y,z,u,v,angle)=>[x+u*Math.cos(angle)-v*Math.sin(angle),y+u*Math.sin(angle)+v*Math.cos(angle),z];
  function book(x,y,z,w,d,h,angle,color,art=-1){
    if(z<.1)contacts.push([x,y,w,d,angle]);
    const cover=Math.min(.058,h*.16);
    slab(x,y,z,w,d,cover,angle,color,M.cloth,.065);
    slab(x,y,z+cover,w-.11,d-.095,h-2*cover,angle,cream,M.edges,.04);
    slab(x,y,z+h-cover,w,d,cover,angle,color,M.cloth,.065,art);
    const spine=local(x,y,z+.01,-w/2+.046,0,angle);
    slab(...spine,.099,d-.046,h-.02,angle,color,M.cloth,.043);
    for(const k of [-.32,.34]){
      const p=local(x,y,z+.075,-w/2+.043,d*k,angle);
      slab(...p,.11,.045,h-.15,angle,bronze,M.metal,.018);
    }
  }
  function paper(x,y,z,w,d,angle,art){slab(x,y,z,w,d,.014,angle,cream,M.matte,.015,art);}
  function pen(a,b,barrel){
    const v=sub(b,a),at=t=>add(a,mul(v,t));
    tube(a,at(.12),.007,.068,silver,M.metal);
    tube(at(.12),at(.70),.068,.073,barrel,M.ceramic);
    tube(at(.70),at(.735),.078,.078,bronze,M.metal);
    tube(at(.735),at(.99),.074,.082,barrel,M.ceramic);
    tube(at(.99),b,.082,.053,silver,M.metal);
    tube(add(at(.79),[0,0,.085]),add(at(.98),[0,0,.092]),.021,.024,silver,M.metal,10);
  }
  slab(0,2.05,-.33,35,16.2,.33,0,[.32,.314,.30],M.desk,.18);
  const deskCount=data.length/12;
  const walnut=[.23,.18,.14];
  slab(0,2,-9,100,98,.16,0,walnut,M.wood,.03);
  slab(0,17.5,-8.8,78,.3,27,0,[.18,.18,.172],M.wall,.04);
  // Rear bookcase, with upright linen bindings and brass spine rules.
  slab(-9.2,13.6,-4,14,3,.22,0,walnut,M.wood);
  for(const x of [-16.1,-9.2,-2.3])slab(x,13.7,-4,.18,3,13,0,walnut,M.wood);
  for(const z of [-.08,4.6,8.8])slab(-9.2,13.7,z,14,3,.20,0,walnut,M.wood);
  for(const z of [.12,4.80])for(let x=-15.6;x<-2.95;){
    if(z<1 && x> -10.6 && x< -8.7){x=-8.7;continue;}
    const w=.40+random()*.35,h=2.6+.95*random(),y=13.65+.18*random(),col=[.15+.22*random(),.13+.17*random(),.11+.13*random()];
    slab(x,y,z,w,1.65,h,0,col,M.cloth,.035);
    for(const f of [.16,.78,.84])slab(x,y-.826,z+h*f,w*.70,.015,.022,0,bronze,M.metal,.005);
    x+=w+.09;
  }
  const shelfLight=scene([-9.65,13.12,4.51]);
  tube([-9.65,13.12,4.51],[-9.65,13.12,4.55],.22,.22,white,M.led);
  for(const x of [-16,16])for(const y of [-4.9,9])slab(x,y,-8.84,.42,.65,8.52,0,black,M.metal);
  slab(0,-8.0,-3.4,7,5,.60,0,[.13,.13,.126],M.cloth,.60);
  for(const x of [-3.7,3.7])tube([x,-9.9,-5.9],[x,-6.4,-2.6],.12,.12,silver,M.metal);
  const casterStart=data.length/12;
  const ink=[.115,.132,.14],olive=[.19,.218,.16],rust=[.31,.184,.146];
  paper(8.7,6.7,.012,3.65,4.65,.10,1);paper(8.8,6.4,.031,3.4,4.38,-.22,3);
  book(10.5,7.05,.06,3.33,4.0,.63,-.48,ink);
  book(10.33,7.15,.69,3.12,3.88,.59,-.67,ink,4);
  book(13.6,6.15,.012,3.36,3.92,.57,-.20,olive);
  book(13.5,6.3,.582,3.10,3.77,.43,-.05,ink);
  book(15.25,-.30,.01,3.6,4.62,.62,.27,rust);book(15.13,-.22,.63,3.68,4.47,.82,.33,ink);
  book(-15.3,-2.65,.015,3.48,4.52,.55,.18,ink);book(-15.24,-2.54,.565,3.51,4.43,.61,.28,olive);
  paper(-9.7,-3.96,.016,3.9,4.25,-.21,2);paper(-8.45,-4.30,.036,3.85,4.15,.35,0);
  book(-10.03,-3.72,.057,2.89,4.18,.28,.24,ink,5);
  pen([-9.85,-5.16,.416],[-9.93,-2.6,.42],silver);
  paper(10.4,-4.06,.018,5.2,3.2,-.15,3);
  paper(11.35,-3.83,.038,3.48,4.22,-.39,2);
  paper(9.60,-3.69,.060,3.30,4.17,-.25,0);
  pen([9.05,-4.90,.155],[10.93,-3.32,.175],[.35,.084,.053]);
  for(const [x,y,a] of [[8.18,-4.36,-.16],[8.01,4.08,-.2],[12.3,4.76,.7]])
    slab(x,y,.013,.91,.31,.018,a,[.79,.67,.34],M.matte,.008);
  // Cup with an open lip, a recessed coffee surface and a loop handle.
  const mx=11.48,my=.43;
  lathe(mx,my,[[.01,.018],[.59,.018],[.67,.066],[.72,.16],[.79,1.38],[.78,1.43],[.728,1.438],[.706,1.396],[.65,.17]], [.63,.585,.50],M.ceramic);
  lathe(mx,my,[[.01,1.13],[.724,1.13],[.731,1.15]], [.085,.050,.029],M.coffee);
  let prev;
  for(let j=0;j<=28;j++){const t=-Math.PI/2+j*Math.PI/28,p=[mx+.68+.56*Math.cos(t),my-.18-.25*Math.cos(t),.80+.43*Math.sin(t)];
    if(prev)tube(prev,p,.114,.114,[.60,.55,.46],M.ceramic,12,false);prev=p;}
  const cupX=-14.08,cupY=2.46;
  lathe(cupX,cupY,[[.01,.0],[.73,.0],[.76,.09],[.74,1.53],[.715,1.57],[.652,1.55],[.65,.12]],[.28,.26,.215],M.metal);
  for(let j=0;j<15;j++){const z=.12+j*.09;lathe(cupX,cupY,[[.74,z],[.759,z+.023],[.74,z+.041]],[.31,.28,.21],M.metal,40);}
  for(let i=0;i<6;i++){const th=i*2.4,ax=cupX+.20*Math.cos(th),ay=cupY+.20*Math.sin(th),end=[cupX+.85*Math.cos(th),cupY+.85*Math.sin(th),2.30+random()*.75];
    pen([ax,ay,.45],end,i%2?black:silver);}
  const trayX=-12.20,trayY=-.10;
  lathe(trayX,trayY,[[0,.04],[.78,.04],[.92,.16],[1.02,.27],[1.02,.32],[.93,.32],[.82,.19],[0,.16]],[.42,.39,.33],M.ceramic);
  function clip(x,y,z,ang){
    const p=(u,v,h)=>local(x,y,z+h,u,v,ang);
    slab(x,y,z,.37,.26,.16,ang,black,M.metal,.032);
    for(const v of [-.11,.11]){const path=[p(-.14,v,.08),p(-.085,v,.38),p(-.095,v,.50),p(0,v,.55),p(.095,v,.50),p(.085,v,.38),p(.14,v,.08)];
      for(let k=1;k<path.length;k++)tube(path[k-1],path[k],.016,.016,bronze,M.metal,8);}
  }
  clip(trayX-.13,trayY,.172,.38);clip(trayX+.27,trayY+.18,.18,-.51);clip(-10.87,-.64,.014,.26);
  // Branches trail down from the pot. Each blade has a curved midrib, a
  // peaked cross-section and vertex normals that roll toward its margins.
  const plantX=15.6,plantY=7.45;
  lathe(plantX,plantY,[[.01,0],[.85,0],[.90,.07],[1.19,2.02],[1.18,2.11],[1.09,2.11],[1.06,1.86]],[.47,.465,.40],M.ceramic);
  lathe(plantX,plantY,[[0,1.88],[1.08,1.88]],[.14,.115,.093],M.matte);
  function blade(start,angle,len,width,tilt){
    const dir=[Math.cos(angle),Math.sin(angle),0],side=[-dir[1],dir[0],0];
    const col=[.21+.10*random(),.32+.13*random(),.105+.06*random()];
    const pos=(t,v)=>{const w=Math.sin(Math.PI*Math.pow(t,.83))**.82;
      return add(start,add(mul(dir,t*len),add(mul(side,v*w*width),[0,0,len*(tilt*t+.21*Math.sin(Math.PI*t))-.13*w*Math.abs(v)])));};
    for(let j=0;j<9;j++)for(const v of [-1,0]){
      const u=j/9,b=(j+1)/9;
      const emit=(t,q)=>{const du=sub(pos(Math.min(1,t+.002),q),pos(Math.max(0,t-.002),q)),dv=add(side,[0,0,-.28*(v+.5)]);
        vertex(pos(t,q),unit(cross(du,dv)),[t,q],col,M.leaf);};
      emit(u,v);emit(b,v);emit(b,v+1);emit(u,v);emit(b,v+1);emit(u,v+1);
    }
  }
  for(let i=0;i<18;i++){
    const a=i===0?-2.13:i*2.399+.20*random(),reach=i===0?4.85:1.2+2.75*random(),drop=.45+2.05*random();
    const stem=t=>[plantX+Math.cos(a+.37*t)*reach*t,plantY+Math.sin(a+.37*t)*reach*t,1.9+1.7*Math.sin(t*2.15)-drop*t*t];
    for(let j=1;j<=8;j++){const t=j/8,p=stem(t);
      tube(stem((j-1)/8),p,.032-.014*t,.031-.014*t,[.25,.29,.13],M.matte,7,false);
      if(j>1)blade(p,a+(j%2?1:-1)*(.48+.58*random()),.64+.46*random(),.27+.16*random(),.20-.67*t+.19*random());
    }
  }
  // The base casts into the desk; the emitting fixture stays outside its
  // own shadow pass. The bar clears the swept volume of the folding sheet.
  lathe(-11.38,4.18,[[0,.012],[1.70,.012],[1.78,.06],[1.80,.14],[1.78,.22],[1.68,.25],[0,.25]],silver,M.metal);
  const casterEnd=data.length/12;
  const joint=[-12.16,5.32,3.33],foot=[-11.91,4.23,.24];
  tube(foot,joint,.247,.236,silver,M.metal,48);
  tube(add(joint,[-.17,0,0]),add(joint,[.24,0,0]),.32,.32,silver,M.metal,48);
  tube(add(joint,[-.18,0,0]),add(joint,[-.173,0,0]),.090,.090,black,M.metal);
  tube(add(joint,[.15,0,0]),[-10.4,5.32,3.33],.163,.165,silver,M.metal,48);
  const left=-10.45,last=2.55,barY=5.32,barZ=3.33;
  const alloy=[.61,.62,.62];
  tube([left,barY,barZ],[last,barY,barZ],.248,.248,alloy,M.metal,64);
  for(const [tip,sign] of [[left,-1],[last,1]])for(let j=0;j<8;j++){
    const a=j*Math.PI/16,b=(j+1)*Math.PI/16;
    tube([tip+sign*.14*Math.sin(a),barY,barZ],[tip+sign*.14*Math.sin(b),barY,barZ],
      .248*Math.cos(a),.248*Math.cos(b),alloy,M.metal,48,false);
  }
  // The opal insert follows the lower front quadrant of the extruded housing.
  for(let i=0;i<12;i++){
    const arc=(x,k)=>[x,barY-.250*Math.cos(-.20+1.25*k/12),barZ-.250*Math.sin(-.20+1.25*k/12)];
    quad(arc(left+.08,i),arc(last-.08,i),arc(last-.08,i+1),arc(left+.08,i+1),white,M.led);
  }
  const emitterA=scene([left+.08,barY-.17,barZ-.20]),emitterB=scene([last-.08,barY-.17,barZ-.20]);
  for(const [x,y,r] of [[mx,my,.69],[plantX,plantY,.96],[cupX,cupY,.75],[trayX,trayY,.85],[-11.38,4.18,1.76]])
    contacts.push([x,y,r*2,r*2,0,true]);
  return {data:new Float32Array(data),count:data.length/12,deskCount,casters:[casterStart,casterEnd-casterStart],contacts,scale,emitterA,emitterB,shelfLight,aim:scene([.2,-.6,0])};
}
function contactTexture(gl,contacts){
  const c=document.createElement('canvas');c.width=1050;c.height=486;
  const ctx=c.getContext('2d');ctx.fillStyle='white';ctx.fillRect(0,0,c.width,c.height);
  // Slab UV increases toward the rear of the desk. Store row zero at the front.
  for(const [x,y,w,d,angle,round] of contacts){
    ctx.save();ctx.translate(525+x*30,(y+6.05)*30);ctx.rotate(angle);
    for(const [spread,alpha] of [[11,.43],[3,.54]]){
      ctx.fillStyle='rgba(0,0,0,'+alpha+')';ctx.filter='blur('+spread+'px)';
      if(round){ctx.beginPath();ctx.ellipse(0,0,w*15,d*15,0,0,tau);ctx.fill();}
      else ctx.fillRect(-w*15,-d*15,w*30,d*30);
    }
    ctx.restore();
  }
  gl.activeTexture(gl.TEXTURE3);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,c);
  gl.generateMipmap(gl.TEXTURE_2D);gl.activeTexture(gl.TEXTURE0);
}
// Original line art for the loose notes and book covers. Drawn once, then
// sampled in the objects' own UV coordinates just like the paper fibres.
function textures(gl){
  const size=512,c=document.createElement('canvas');c.width=4*size;c.height=2*size;
  const ctx=c.getContext('2d'),equations=['dℓ² = du² + r(u)² dφ²','gᵢⱼ = ∂ᵢX · ∂ⱼX','K = −r″(u) / r(u)','γ(s) = (u(s), φ(s))','L = ½ (u̇² + r² φ̇²)','r² φ̇ = const.','X(θ,φ) = (r cos φ, r sin φ, z)'];
  function line(points){ctx.beginPath();points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.stroke();}
  function diagram(type,cx,cy,s){
    const pos=(u,v)=>{
      const r=type===0?.30+.69*v*v:type===1?.69+.25*Math.cos(Math.PI*v):.64+.27*Math.cos(Math.PI*v);
      return [cx+s*(r*Math.cos(u)+.17*v),cy+s*(.26*r*Math.sin(u)-.73*v)];
    };
    for(let j=0;j<=16;j++)line(Array.from({length:85},(_,i)=>pos(i*tau/84,j/8-1)));
    for(let j=0;j<32;j++)line(Array.from({length:37},(_,i)=>pos(tau*j/32,i/18-1)));
  }
  for(let i=0;i<6;i++){
    ctx.save();ctx.translate(i%4*size,Math.floor(i/4)*size);ctx.beginPath();ctx.rect(0,0,size,size);ctx.clip();
    const dark=i>=4;ctx.fillStyle=dark?(i===4?'#202428':'#25272a'):['#e1d9c7','#e2d8c3','#d6cfbe','#dfd6c3'][i];ctx.fillRect(0,0,size,size);
    if(!dark){
      ctx.strokeStyle=i===1?'#c0b6a0':'#c3bdac';ctx.lineWidth=.70;
      for(let y=30;y<size;y+=18)line([[17,y],[496,y]]);
      if(i===1||i===3)for(let x=26;x<size;x+=18)line([[x,16],[x,497]]);
      if(i%2===0){ctx.strokeStyle='#c8998b';line([[57,5],[57,505]]);
        ctx.fillStyle='#49443b';for(let y=28;y<size;y+=33){ctx.beginPath();ctx.arc(16,y,4.1,0,tau);ctx.fill();}}
      ctx.fillStyle='#514b42';ctx.font='italic 17px Georgia';ctx.fillText(['Surface of revolution','Local coordinates','Notes on curvature','Cross section'][i],72,54);
      ctx.lineWidth=1.32;ctx.strokeStyle='#655f54';diagram(i===2?1:0,266,193,i===1?73:99);
      ctx.font='italic 15px Georgia';
      for(let k=0;k<7;k++){const x=62+(k%3)*17;ctx.save();ctx.translate(x,317+k*24);ctx.rotate(.010*Math.sin(k*2+i));ctx.fillText(equations[(i*2+k)%equations.length],0,0);ctx.restore();}
      for(let j=0;j<2;j++){const x=353,y=327+j*85;ctx.strokeStyle='#766d60';ctx.lineWidth=1.1;line([[x,y-12],[x,y+39],[469,y+39]]);
        line(Array.from({length:40},(_,k)=>[x+3+k*2.7,y+32-30*Math.exp(-((k-15-j*5)**2)/65)]));}
    }else if(i===4){
      ctx.strokeStyle='#96886b';ctx.lineWidth=1.25;diagram(1,255,187,118);
      ctx.fillStyle='#c5b490';ctx.font='21px Georgia';ctx.textAlign='center';ctx.fillText('DIFFERENTIAL GEOMETRY',256,345);
      ctx.font='14px Georgia';ctx.fillText('S U R F A C E S     &     C U R V A T U R E',256,379);
      ctx.fillRect(220,421,72,1);
    }else{
      ctx.fillStyle='#17191b';ctx.fillRect(416,0,16,512);ctx.fillStyle='#3f4141';ctx.fillRect(418,0,2,512);
      ctx.strokeStyle='#383b3c';ctx.lineWidth=1.7;ctx.strokeRect(13,12,486,488);ctx.fillStyle='#646660';ctx.font='12px Georgia';ctx.fillText('FIELD NOTES',31,474);
    }
    ctx.restore();
  }
  const texture=gl.createTexture();gl.activeTexture(gl.TEXTURE2);gl.bindTexture(gl.TEXTURE_2D,texture);
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,c);gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
  const ext=gl.getExtension('EXT_texture_filter_anisotropic');
  if(ext)gl.texParameterf(gl.TEXTURE_2D,ext.TEXTURE_MAX_ANISOTROPY_EXT,Math.min(8,gl.getParameter(ext.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
  gl.activeTexture(gl.TEXTURE0);
  gl.activeTexture(gl.TEXTURE3);gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());
  gl.activeTexture(gl.TEXTURE0);
}
root.PortalDesk={build,textures,contactTexture};
})(globalThis);
