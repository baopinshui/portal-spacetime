const cv=document.createElement('canvas'), gl=cv.getContext('webgl2',{alpha:false,depth:false,antialias:false,preserveDrawingBuffer:true});
if(!gl)throw Error('Field WebGL2 unavailable');
const prog=gl.createProgram();
for(const [kind,id] of [[gl.VERTEX_SHADER,'vert'],[gl.FRAGMENT_SHADER,'frag']]){
  const sh=gl.createShader(kind);gl.shaderSource(sh,document.getElementById(id).textContent);gl.compileShader(sh);gl.attachShader(prog,sh);
  if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh));
}
gl.linkProgram(prog);if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));
gl.useProgram(prog);gl.bindVertexArray(gl.createVertexArray());
const loc=n=>gl.getUniformLocation(prog,n), f=(n,x)=>gl.uniform1f(loc(n),x),i=(n,x)=>gl.uniform1i(loc(n),x);
const tex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tex);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA32F,16,2,0,gl.RGBA,gl.FLOAT,null);
gl.uniform3f(loc('uParams'),1.533333,.766667,.345);gl.uniform4f(loc('uMotion'),.90/55,0.,0.,2.);
gl.uniform4i(loc('uCounts'),2,3,2,7);i('uRKStages',4);i('uRefine',6);i('uReject',4);
f('uStep',.08);f('uLookback',150.);i('uBudget',3200);i('uColorShift',1);i('uDoppler',1);
i('uCameraChart',0);i('uCameraPair',0);i('uBody',0);
window.fieldFrame=(k,diagnostic=0)=>{
  const w=960,h=1080;
  if(cv.width!==w||cv.height!==h){cv.width=w;cv.height=h;}
  gl.viewport(0,0,w,h);gl.uniform2f(loc('uResolution'),w,h);
  // Lens at the upper quarter of the physical diameter, with a horizontal optical axis.
  const z=15.6,x=.30;gl.uniform3f(loc('uEye'),x,1.15,z);
  gl.uniform3f(loc('uForward'),0,0,-1);gl.uniform3f(loc('uRight'),1,0,0);gl.uniform3f(loc('uUp'),0,1,0);
  f('uFov',Math.tan(52*Math.PI/360));f('uTime',k/60*55+z);i('uDebug',diagnostic);
  gl.drawArrays(gl.TRIANGLES,0,3);
  return cv;
};
