from pathlib import Path
import sys, json,subprocess as sp,os,time,threading,base64,tempfile,shutil
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer as HTTPServer
d=Path(__file__).resolve().parent
root=d.parents[1]
template=root/'剪辑/场景模板/绿板桌面'
media=root/'剪辑/视频'
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/bin/ffmpeg.exe'))
def read(n):return n.read_text('utf-8-sig')
def build():
 s=read(template/'desk.html').split('<script data-source="embedding/render.js">')[0]
 def change(x,y):
    nonlocal s
    assert s.count(x)==1,(x,s.count(x))
    s=s.replace(x,y)
 change('  const program=gl.createProgram();','  const dg=gl.getExtension("WEBGL_debug_renderer_info");window.adapter=dg?gl.getParameter(dg.UNMASKED_RENDERER_WEBGL):"unknown";const program=gl.createProgram();')
 change('uniform vec4 markerA,markerB,castState,exitClip;', 'uniform sampler2D passageImage;uniform vec2 sceneSize;uniform vec4 sheetStock;uniform vec4 markerA,markerB,castState,exitClip;')
 change("const names='signatureInk","const names='passageImage sceneSize sheetStock signatureInk")
 change('  const cage=cageGeometry(gl);','''  const cage=cageGeometry(gl);
  const texPass=gl.createTexture();gl.activeTexture(gl.TEXTURE8);
  gl.bindTexture(gl.TEXTURE_2D,texPass);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([0,0,0,255]));
  gl.uniform1i(U.passageImage,8);gl.activeTexture(gl.TEXTURE0);''')
 change('    const aspect=width/height;','''    const aspect=width/height;
    gl.uniform4fv(U.sheetStock,window.sheetStock);
    if(window.passage){
      gl.activeTexture(gl.TEXTURE8);gl.bindTexture(gl.TEXTURE_2D,texPass);
      gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
      gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,window.passage);
      gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);
      gl.uniform2f(U.sceneSize,width,height);gl.activeTexture(gl.TEXTURE0);
    }''')
 change('right=C.unit(cross(forward,[0,0,1])),up=cross(right,forward);','right=C.unit(cross(forward,cam.up)),up=cross(right,forward);')
 change('const paper=geometryBuffer(gl,false),environment=', 'const model=geometryBuffer(gl,true),paper=geometryBuffer(gl,false),environment=')
 change('const shadowKey=[isolated,','''const asset=window.asset;
    if(asset!==model.current){gl.bindBuffer(gl.ARRAY_BUFFER,model.buffer);gl.bufferData(gl.ARRAY_BUFFER,asset.data,gl.DYNAMIC_DRAW);model.current=asset;}
    function prop(){gl.bindVertexArray(model.vao);gl.uniform1i(U.kind,0);gl.drawArrays(gl.TRIANGLES,0,asset.data.length/12);}
    const shadowKey=[asset.key,isolated,''')
 change('gl.drawArrays(gl.TRIANGLES,...desk.casters);','gl.drawArrays(gl.TRIANGLES,...desk.casters);prop();')
 change('gl.drawArrays(gl.TRIANGLES,0,desk.count);','gl.drawArrays(gl.TRIANGLES,0,desk.count);prop();')
 # Use the template's actual two-sided paper BRDF, fibre layers, edge and graphite shader.
 start=s.index('  float hemi=.5+.5*n.z;',s.index('// Indirect shade on the two faces'))
 end=s.index('  if(diagram.y>0. && kind==1',start)
 paper=s[start:end].replace('kind==2','collar').replace('selectedStrip?1.-flatten:1.','material==17?1.-observer.z:1.')
 paper=paper.replace('  vec3 local=unscaledPaper-vec3(0.,0.,paperLift+.045);','')
 change('    float gloss=18.,spec=.035;','    float gloss=18.,spec=.035;\n'+read(d/'paper.glsl').replace('/*STOCK_PAPER*/',paper))
 change('float r=length(xy)/castState.z;', 'float r=length(xy)/(j==0?castState.z:.96);')
 change('    if(material==1 && n.z>.94){','''    if(material==1 && n.z>.94){''')
 change('      float shade=0.;','''      float shade=0.;
      if(diagram.w>0.){
        vec2 a=table-diagram.xy;
        vec2 b=vec2(table.x-.65,table.y-1.);
        shade+=.28*diagram.w*exp(-dot(a,a)*1.95);
      }''')
 change('  if(shadowPass){\n    if(kind==1','''  if(shadowPass){
    if(kind==0 && (surface.w==20.||surface.w==21.||surface.w==22.))discard;
    if(kind==1''')
 frag=read(template/'release-desk.frag')
 frag=frag[frag.index('uniform highp sampler2D nodes'):frag.index('in vec2 radialParam,meridianParam;in vec2 diskParam;uniform int entryPatch;')]
 frag='#version 300 es\nprecision highp float;precision highp int;precision highp sampler2D;\n'+frag+'\n'+read(d/'rays.glsl')
 return s+'<script>\nwindow.gateShader='+json.dumps(frag)+';\n'+read(d/'shot.js').replace('function renderRays(cam,ma,mb,pass,pos,W){/*OPTICS*/}',read(template/'bvh.js')+'\n'+read(d/'raypass.js'))+'\n</script></body></html>'
def render(width,ks,subdir):
 html=build()
 path=d/subdir;path.mkdir(exist_ok=True)
 renderIDs=[k for k in ks if not (path/f'{k}.png').exists() or width!=1920 or subdir!='frames']
 if not renderIDs:return
 done=[];begin=time.monotonic()
 class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def handle(self):
        try:super().handle()
        except ConnectionResetError:
            if done!=renderIDs:raise
    def log_message(self,*args):pass
    def send(self,value):
        self.send_response(200)
        if len(done)>=len(renderIDs) or None in done:self.send_header('Connection','close')
        self.send_header('Content-Type','text/html;charset=utf-8');self.send_header('Content-Length',str(len(value)));self.end_headers();self.wfile.write(value)
    def do_GET(self):
        if self.path!='/':self.send(b'');return
        self.send(html.replace('/*FRAME_LIST*/',json.dumps([width,renderIDs])).encode())
    def do_POST(self):
        raw=self.rfile.read(int(self.headers['Content-Length']))
        if self.path=='/error':print('RENDER ERROR',raw.decode()[:1500],flush=True);done.append(None)
        elif self.path=='/meta':print(raw.decode()[:550],flush=True)
        else:
            k=renderIDs[len(done)];raw=base64.b64decode(raw)
            assert self.path==f'/{k}' and raw.startswith(b'\x89PNG')
            (path/f'{k}.png').write_bytes(raw)
            done.append(k)
            if len(done)%35==0 or len(done)==1 or len(done)==len(renderIDs):print('frame',k,len(done),'/',len(renderIDs),round(time.monotonic()-begin,1),'s',flush=True)
        self.send(b'OK')
 with HTTPServer(('127.0.0.1',0),Handler) as server:
    server.timeout=.08
    prof=Path(tempfile.mkdtemp(prefix='render-',dir=d))
    cmd=['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--disable-background-timer-throttling','--disable-renderer-backgrounding','--disable-backgrounding-occluded-windows','--disable-accelerated-2d-canvas','--disable-background-networking','--no-first-run','--no-default-browser-check','--user-data-dir='+str(prof),'http://127.0.0.1:'+str(server.server_port)+'/']
    with (d/(subdir+'.log')).open('w') as log:
        proc=sp.Popen(cmd,stdout=log,stderr=log,creationflags=sp.CREATE_NO_WINDOW)
        try:
            tick=time.monotonic()
            while len(done)<len(renderIDs) and None not in done and time.monotonic()-tick<55 and proc.poll() is None:
                n=len(done);server.handle_request()
                if n!=len(done):tick=time.monotonic()
            assert done==renderIDs,('failed',len(done),len(renderIDs))
        finally:
            proc.terminate();proc.wait()
            time.sleep(.5)
            if prof.resolve().parent==d:shutil.rmtree(prof,ignore_errors=True)
if __name__=='__main__':
 import itertools
 width=int(sys.argv[1]); seq=[]
 for part in sys.argv[3:]:
    seq+=list(range(*map(int,part.split(':')))) if ':' in part else [int(part)]
 render(width,seq,sys.argv[2])
