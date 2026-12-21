const fs=require('fs'),path=require('path'),assert=require('assert'),{chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright')),{c,P}=require('./proper-runtime.cjs')();
const I=[[1,0,0],[0,1,0],[0,0,1]],keys=[{tau:0},{tau:2,a:[.03,-.02,.04],omega:[.06,.07,-.04]},{tau:5,a:[-.04,.025,.015],omega:[-.03,.08,.06]},{tau:8}],mouths=[{center:[-20,0,0],basis:I,motion:{keys}},{center:[20,6,0],basis:I,motion:{keys:keys.map(k=>({...k,a:k.a&&P.mul(k.a,-.6),omega:k.omega&&P.mul(k.omega,.4)}))}}];
let g=new c.PortalGeometry({R:2,a:.3,h:.12,mouths});P.setup(g);
const rows=[];
for(const h of process.env.UNIT_FLOW?[.19,.019,.002,.00002]:[g.h]){
if(process.env.UNIT_FLOW){g=new c.PortalGeometry({R:2,a:h*Math.PI/2,h,mouths});P.setup(g);}
for(const chart of [1,2,3])for(const t of [1.1,3.3,6.5])for(const s of [-.2,0,.19]){
 const normal=process.env.UNIT_FLOW?s*5*g.h:s,z=chart===3?[t,normal,.43,.71]:[t,.41,-.28,normal],p=[-1.2,.4,chart===3&&process.env.UNIT_FLOW?-.3*g.h:-.3,.23],M=P.metric(g,{chart,q:z.slice(1)},t),dp=z.map((_,j)=>{const a=z.slice(),b=z.slice(),h=j===(chart===3?1:3)?Math.min(1e-5,g.h*1e-4):1e-5;a[j]+=h;b[j]-=h;const H=z=>.5*P.dot(p,P.metric(g,{chart,q:z.slice(1)},z[0]).solve(p));return -(H(a)-H(b))/(2*h);});
 const dz=M.solve(p);if(process.env.UNIT_FLOW){for(let j=0;j<4;j++){if(j!==(chart===3?1:3))dz[j]*=g.h;if(!(chart===3&&j===2))dp[j]*=g.h;}}
 const frame=[M.N,...M.beta];if(process.env.UNIT_FLOW&&chart===3)frame[2]*=g.h;rows.push({chart,z,p,controls:g.proper.tracks.map(tr=>tr.controls(t)),dz,dp,frame,params:[g.R,g.a,g.h]});
}
}
const source=`#version 300 es
precision highp float;precision highp int;
const float PI=3.141592653589793,HALFPI=1.570796326794897;
uniform vec3 uParams;uniform int uProperPairs[8],uProperStages;
uniform vec2 uGluing[8];uniform vec3 ua[2],uw[2],uad[2],uwd[2];
uniform vec4 testZ,testP;uniform int testChart;
struct PC{vec3 a,w,ad,wd;};
PC pmControls(int m,float t){PC C;C.a=ua[m];C.w=uw[m];C.ad=uad[m];C.wd=uwd[m];return C;}
vec4 glueFour(int m,vec4 k,bool inverse){if(m%2==1)k.y*=uGluing[m/2].y;return k;}
${fs.readFileSync(path.join(__dirname,'../proper-portal/metric.glsl'),'utf8')}
${fs.readFileSync(path.join(__dirname,'../proper-portal/hamilton.glsl'),'utf8')}
${process.env.UNIT_FLOW?fs.readFileSync(path.join(__dirname,'../proper-portal/unit-flow.glsl'),'utf8'):''}
layout(location=0)out vec4 outZ;layout(location=1)out vec4 outP;layout(location=2)out vec4 outFrame;
void main(){${process.env.UNIT_FLOW?'vec4 z=testZ,p=testP;z[testChart==3?1:3]/=uParams.z;if(testChart==3)p.z/=uParams.z;pgUnitFlow(0,testChart,z,p,outZ,outP);':'pgFlow(0,testChart,testZ,testP,outZ,outP);'}PG G=pgMetric(0,testChart,testZ);outFrame=vec4(G.N,G.beta);${process.env.UNIT_FLOW?'if(testChart==3)outFrame.z*=uParams.z;':''}}`;
(async()=>{const browser=await chromium.launch({channel:'msedge',headless:true,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer']});try{const page=await browser.newPage();const out=await page.evaluate(async({source,rows,params})=>{
 const canvas=document.createElement('canvas');canvas.width=canvas.height=1;const gl=canvas.getContext('webgl2');if(!gl.getExtension('EXT_color_buffer_float'))throw Error('No floating point target');const program=gl.createProgram();
 for(const [type,src] of [[gl.VERTEX_SHADER,'#version 300 es\nvoid main(){gl_Position=vec4(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.,0.,1.);}'],[gl.FRAGMENT_SHADER,source]]){const shader=gl.createShader(type);gl.shaderSource(shader,src);gl.compileShader(shader);gl.attachShader(program,shader);}gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));gl.useProgram(program);gl.bindVertexArray(gl.createVertexArray());
 const framebuffer=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,framebuffer);const attachments=[];
 for(let i=0;i<3;i++){const texture=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,texture);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA32F,1,1,0,gl.RGBA,gl.FLOAT,null);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0+i,gl.TEXTURE_2D,texture,0);attachments.push(gl.COLOR_ATTACHMENT0+i);}gl.drawBuffers(attachments);gl.viewport(0,0,1,1);
 const loc=n=>gl.getUniformLocation(program,n);gl.uniform3fv(loc('uParams'),params);gl.uniform1i(loc('uProperPairs[0]'),1);gl.uniform1i(loc('uProperMotionBits[0]'),3);gl.uniform1i(loc('uProperStages'),4);gl.uniform2fv(loc('uGluing[0]'),[0,-1]);const result=[];
 for(const r of rows){gl.uniform3fv(loc('uParams'),r.params);for(const [name,key] of [['ua','a'],['uw','w'],['uad','ad'],['uwd','wd']])gl.uniform3fv(loc(name+'[0]'),r.controls.flatMap(c=>c[key]));gl.uniform4fv(loc('testZ'),r.z);gl.uniform4fv(loc('testP'),r.p);gl.uniform1i(loc('testChart'),r.chart);gl.drawArrays(gl.TRIANGLES,0,3);const values=[];for(let i=0;i<3;i++){gl.readBuffer(attachments[i]);const data=new Float32Array(4);gl.readPixels(0,0,1,1,gl.RGBA,gl.FLOAT,data);values.push([...data]);}result.push(values);}if(gl.getError())throw Error('WebGL error');return result;
 },{source,rows,params:[g.R,g.a,g.h]});let worst=0;out.forEach((sets,i)=>sets.forEach((a,j)=>{const b=rows[i][['dz','dp','frame'][j]];a.forEach((v,k)=>{const error=Math.abs(v-b[k])/Math.max(1,Math.abs(b[k]));worst=Math.max(worst,error);assert(error<3e-6,JSON.stringify({i,j,k,gpu:v,cpu:b[k],error}));});}));console.log('PASS actual GPU metric and Hamiltonian against independent CPU finite differences',{cases:rows.length,worst});
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1);});
