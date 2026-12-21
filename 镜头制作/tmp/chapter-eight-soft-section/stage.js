async ({w,h,ss,cfg,topo,R,a,D,vs,fs,verts,indices})=>{
 const d=portalDebug,base=d.gl,canvas=(x,y)=>{let c=document.createElement('canvas');c.width=x;c.height=y;return c;};
 const W=w*ss,H=h*ss;
 const matte=canvas(W,H),blend=matte.getContext('2d',{alpha:false});
 const layer=canvas(W,H),gl=layer.getContext('webgl2',{alpha:true,antialias:false,premultipliedAlpha:true});
 const out=canvas(w,h),ctx=out.getContext('2d',{alpha:false});ctx.imageSmoothingQuality='high';
 function program(v,f){
   const p=gl.createProgram();
   for(const [type,src] of [[gl.VERTEX_SHADER,v],[gl.FRAGMENT_SHADER,f]]){
     let shader=gl.createShader(type);gl.shaderSource(shader,src);gl.compileShader(shader);
     if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(shader));
     gl.attachShader(p,shader);
   }
   gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));
   return p;
 }
 const P=program(vs,fs);gl.useProgram(P);
 const U={},loc=k=>U[k]??(U[k]=gl.getUniformLocation(P,k)),set=(k,v)=>gl.uniform1f(loc(k),v),vec=(k,v)=>gl.uniform3fv(loc(k),v);
 const bytes=b=>{const s=atob(b),u=new Uint8Array(s.length);for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);return u};
 gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,bytes(verts),gl.STATIC_DRAW);
 gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,3,gl.FLOAT,false,12,0);
 gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,bytes(indices),gl.STATIC_DRAW);
 gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());
 const rows=Math.ceil(topo.nv/256),pad=new Float32Array(256*rows*4);
 gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA32F,256,rows);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
 gl.viewport(0,0,W,H);
 gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LESS);
 gl.frontFace(gl.CW);
 gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
 set('radius',R);set('depth',a);set('ss',W/1920);
 const [ns,nt]=topo.triCount;
 function cube(data,sign,scale){
    pad.set(new Float32Array(bytes(data).buffer));
    gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,256,rows,gl.RGBA,gl.FLOAT,pad);
    set('hand',sign);set('mouthX',-sign*D);set('scale',scale);
    gl.disable(gl.BLEND);gl.disable(gl.CULL_FACE);gl.depthMask(true);gl.uniform1i(loc('ghost'),0);
    gl.drawElements(gl.TRIANGLES,ns,gl.UNSIGNED_SHORT,0);
    gl.enable(gl.BLEND);gl.enable(gl.CULL_FACE);gl.depthMask(false);gl.uniform1i(loc('ghost'),1);
    gl.cullFace(gl.FRONT);gl.drawElements(gl.TRIANGLES,nt,gl.UNSIGNED_SHORT,ns*2);
    gl.cullFace(gl.BACK);gl.drawElements(gl.TRIANGLES,nt,gl.UNSIGNED_SHORT,ns*2);
    gl.depthMask(true);
 }
 const mouths=cfg.mouths.map((m,i)=>({...m,center:[i?D:-D,0,0],basis:[[1,0,0],[0,1,0],[0,0,1]],clock:0,weylScale:1,gluing:i?undefined:{handedness:'preserve',twist:0}}));
 cfg.params={R,a,h:2*a/Math.PI};cfg.settings.scale=1;
 let last=-1;
 function background(o,L){
    if(last!==L){
        const pair=[{...mouths[0],weylScale:L},mouths[1]];
        d.setScene({...cfg,mouths:pair,camera:o.camera});d.setPaused(true);d.setSettings({scale:1});last=L;
    }
    d.shade(o.fov);d.setCamera(o.camera);d.renderOnce();
    if(base.isContextLost()||base.getError()||base.canvas.width!==W||base.canvas.height!==H)throw Error('v3.3 dimensions '+base.canvas.width+' vs '+W);
    blend.drawImage(base.canvas,0,0);
 }
 window.shot=({o,A,B})=>{
    const edge=y=>W*.5-W*.5/o.tan*(o.axes[2][0]+o.tan*(H-2*y)/W*o.axes[1][0])/o.axes[0][0];
    const top=edge(0),bot=edge(H);
    const left=Math.max(top,bot)>0,right=Math.min(top,bot)<W;
    // A and B relate the same observer time to different slices. The
    // two native backgrounds differ only on the far-side portal images.
    if(left)background(o,o.scale);
    if(right&&(!left||Math.abs(o.remote-o.scale)>1.e-6)){
        blend.save();if(left){
            blend.beginPath();blend.moveTo(top,0);blend.lineTo(W,0);blend.lineTo(W,H);blend.lineTo(bot,H);
            blend.closePath();blend.clip();
        }
        background(o,o.remote);blend.restore();
    }
    gl.clearColor(0.,0.,0.,0.);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
    vec('cam',o.eye);vec('right',o.axes[0]);vec('up',o.axes[1]);vec('forward',o.axes[2]);set('tanHalf',o.tan);
    if(left)cube(A,1,o.scale);
    if(right)cube(B,-1,1);
    if(gl.isContextLost()||gl.getError())throw Error('overlay');
    blend.drawImage(layer,0,0);
    ctx.drawImage(matte,0,0,w,h);
    return out.toDataURL('image/png').split(',')[1];
 };
 return [W,H,ns,nt];
}
