function verify(vertex){
 const gl=document.createElement('canvas').getContext('webgl2'),prog=gl.createProgram();
 for(const [type,src] of [[gl.VERTEX_SHADER,vertex],[gl.FRAGMENT_SHADER,'#version 300 es\nprecision highp float;out vec4 c;void main(){c=vec4(1.);}']]){
   const sh=gl.createShader(type);gl.shaderSource(sh,src);gl.compileShader(sh);gl.attachShader(prog,sh);
 }
 gl.transformFeedbackVaryings(prog,['pos'],gl.INTERLEAVED_ATTRIBS);gl.linkProgram(prog);
 if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));
 gl.useProgram(prog);const U=k=>gl.getUniformLocation(prog,k);
 const uv=[];for(const x of [0,.072,.25,.37,.5,.623,.84,1])for(let i=0;i<73;i++)uv.push((i+.23)/73,x);
 const input=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,input);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(uv),gl.STATIC_DRAW);
 gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);gl.enableVertexAttribArray(0);
 const out=gl.createBuffer(),xyz=new Float32Array(uv.length*1.5);
 gl.bindBuffer(gl.TRANSFORM_FEEDBACK_BUFFER,out);gl.bufferData(gl.TRANSFORM_FEEDBACK_BUFFER,xyz.byteLength,gl.DYNAMIC_READ);gl.bindBufferBase(gl.TRANSFORM_FEEDBACK_BUFFER,0,out);
 gl.enable(gl.RASTERIZER_DISCARD);gl.uniform1f(U('scale'),1);gl.uniform1f(U('aspect'),1);gl.uniform1f(U('stretch'),1);
 const D=DynamicPortal,R=D.cfg.R,h=D.cfg.h,a=D.cfg.a;
 let maxError=0,iiReset=0,iResidual=0,count=0,maxHidden=0;const earliest={};
 for(const material of [0,1])for(const model of [0,1])for(const turns of [0,.25,.5,1,1.4,2]){
   gl.uniform1i(U('material'),material);gl.uniform1i(U('model'),model);gl.uniform1f(U('turns'),turns);
   const view=material?35*Math.PI/180:0;gl.uniform1f(U('viewAngle'),view);
   gl.beginTransformFeedback(gl.POINTS);gl.drawArrays(gl.POINTS,0,uv.length/2);gl.endTransformFeedback();gl.getBufferSubData(gl.TRANSFORM_FEEDBACK_BUFFER,0,xyz);
   const actualTime=turns*2*Math.PI/D.cfg.omega;
   for(let j=0;j<uv.length/2;j++){
     const u=uv[2*j],x=uv[2*j+1],s=(x-.5)*Math.PI*h,b=a-h*Math.cos(s/h);
     const p=Array.from(xyz.subarray(3*j,3*j+3));
     const f=D.blend(s)[0],q=D.quaternion(model,f,0,0,D.motion(actualTime)).q;
     let ch,uu,vv;
     if(material||model===0){
       const v=4*u,t=v%1;
       if(v<1){ch=3;vv=0;uu=Math.PI*(t-.5);}
       else if(v<2){ch=1;uu=R*(1-2*t);vv=0;}
       else if(v<3){ch=3;vv=Math.PI;uu=Math.PI*(.5-t);}
       else{ch=2;uu=R*(2*t-1);vv=0;}
     }else{
       const qi=[q[0],-q[1],-q[2],-q[3]],l=D.qb(qi,qi,[p[0],0,p[1]]),r=Math.hypot(l[0],l[1]);
       if(r<R){ch=l[2]>=0?1:2;uu=l[0];vv=l[1];}
       else{ch=3;uu=Math.atan2(l[2],r-R);vv=Math.atan2(l[1],l[0]);}
     }
     const Y=D.geometry(model,[actualTime,uu,vv,s],ch).Y;
     const want=[Y[0],Y[2],Math.cos(view)*Y[3]+Math.sin(view)*Y[1]];
     maxError=Math.max(maxError,...p.map((v,i)=>Math.abs(v-want[i])));
     if(!material&&model===1)maxError=Math.max(maxError,Math.abs(Y[1]));
     if(material&&model===1)maxHidden=Math.max(maxHidden,Math.abs(Y[1]));
     count++;
   }
   const id=material+','+model;
   if(turns===0)earliest[id]=xyz.slice();
   if(turns===2){const diff=xyz.reduce((m,v,i)=>Math.max(m,Math.abs(v-earliest[id][i])),0);
     if(model===1)iiReset=Math.max(iiReset,diff);else iResidual=Math.max(iResidual,diff);}
 }
 if(!(maxError<.0004&&iiReset<.00005&&iResidual>1&&maxHidden>1))throw Error(JSON.stringify({count,maxError,iiReset,iResidual,maxHidden}));
 return {count,maxError,iiReset,iResidual,maxHidden};
}
