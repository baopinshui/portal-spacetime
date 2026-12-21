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
 change('right=C.unit(cross(forward,[0,0,1])),up=cross(right,forward);','right=C.unit(cross(forward,cam.up)),up=cross(right,forward);')
 change('const paper=geometryBuffer(gl,false),environment=', 'const model=geometryBuffer(gl,true),paper=geometryBuffer(gl,false),environment=')
 change('const shadowKey=[isolated,','''const asset=window.asset;
    if(asset!==model.current){gl.bindBuffer(gl.ARRAY_BUFFER,model.buffer);gl.bufferData(gl.ARRAY_BUFFER,asset.data,gl.DYNAMIC_DRAW);model.current=asset;}
    function prop(){gl.bindVertexArray(model.vao);gl.uniform1i(U.kind,0);gl.drawArrays(gl.TRIANGLES,0,asset.data.length/12);}
    const shadowKey=[asset.key,isolated,''')
 change('gl.drawArrays(gl.TRIANGLES,...desk.casters);','gl.drawArrays(gl.TRIANGLES,...desk.casters);prop();')
 change('gl.drawArrays(gl.TRIANGLES,0,desk.count);','gl.drawArrays(gl.TRIANGLES,0,desk.count);prop();')
 change('    float gloss=18.,spec=.035;','    float gloss=18.,spec=.035;\\n'.replace('\\n','\n')+read(d/'fabric.glsl'))
 change('      float shade=0.;','''      float shade=0.;
      for(int i=0;i<2;i++){
        vec2 delta=table-vec2(.65+(i==0?-2.55:2.55),1.);
        shade+=diagram.w*(i==0?.39:.22)*exp(-dot(delta,delta)*(i==0?.97:.36));
      }''')
 return s+'<script>\n'+read(d/'stage.js')+'\n</script></body></html>'
if __name__=='__main__':(d/'stage.html').write_text(build(),'utf8')
