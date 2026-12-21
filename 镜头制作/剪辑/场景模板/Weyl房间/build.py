"""Build the standalone film and desktop entry from the local green desk template."""
from pathlib import Path
import re,base64
here=Path(__file__).resolve().parent
root=here.parents[2]
desk=here.parent/'绿板桌面'
def read(p):return p.read_text(encoding='utf-8-sig')
def part(s,a,b):
    i=s.index(a)
    return s[i:s.index(b,i+len(a))]
def swap(s,a,b):
    if s.count(a)!=1:raise ValueError(a)
    return s.replace(a,b)
def assets():
    base=read(desk/'desk.html')
    obj=part(base[base.index('<script data-source="embedding/desk.js">'):],'const tau=Math.PI*2;', 'function contactTexture(gl,contacts)')
    obj=swap(obj,'function build(g){','function furniture(){')
    obj=swap(obj,'scale=Math.max(1,g.X/3.6),center=[0,g.Y+Math.PI*g.h/2,0]','scale=1,center=[0,0,0]')
    obj=swap(obj,'13.7,-4,.18,3,13,0','13.7,-8.84,.18,3,17.84,0')
    # Keep the furniture rigid. Slide and rotate the bookcase along the cylinder as a unit.
    obj=swap(obj,'function scene(p){return add(center,mul(rotate(p),scale));}', '''let shelf=false;
  const sweep=14*Math.PI/180;
  function scene(p){
    if(shelf)p=add([-13.65,13.7,0],rot(sub(p,[-9.2,13.7,0]),sweep));
    return add(center,mul(rotate(p),scale));
  }''')
    obj=swap(obj,'...rotate(n),...uv','...rotate(shelf?rot(n,sweep):n),...uv')
    obj=swap(obj,'// Rear bookcase','shelf=true; // Rear bookcase')
    obj=swap(obj,'  for(const x of [-16,16])','  shelf=false;\n  for(const x of [-16,16])')
    obj=obj.replace('wall:10,wood:11,floor:31','wood:11')
    obj=swap(obj,'  chair();','  const chairStart=data.length;chair();const chairEnd=data.length;')
    obj=swap(obj,'count:data.length/12,deskCount,casters:[casterStart,casterEnd-casterStart],','chairStart,chairEnd,')
    obj='\n'.join(line for line in obj.splitlines() if not any(t in line for t in ('  slab(0,2,-9,','  slab(0,17.5,-8.8,','const casterStart=', 'const casterEnd=', 'const deskCount=')))
    obj+=part(base,'function contactTexture(gl,contacts)', 'window.contactImg=').replace('gl,contacts','contacts')+'return c;}\n'
    obj+=part(base,'function textures(gl){','const texture=gl.createTexture();gl.activeTexture(gl.TEXTURE2)').replace('textures(gl)','textures()')+'return c;}\n'
    obj+=part(base,'function paperTexture(gl){','window.fibreImg=').replace('paperTexture(gl)','paperTexture()')+'return c;}\n'
    obj+=part(base,"const inkCanvas=document.createElement('canvas');","gl.activeTexture(gl.TEXTURE7);")
    bvh=read(desk/'bvh.js')
    bvh=part(bvh,' const tris=[]','\n}').replace(',co=.08/Math.hypot(.08,1.13),si=-1.13/Math.hypot(.08,1.13)','')
    bvh=swap(bvh,',x=data[t]/worldScale,y=(data[t+1]-cy)/worldScale','')
    bvh=bvh.replace('data[t+2]+deskZ','data[t+2]').replace('window.shellAtlas','textures()').replace('window.contactImg','contactTexture(model.contacts)').replace('window.fibreImg','paperTexture()').replace('window.signatureTextureImage','inkCanvas')
    bvh=swap(bvh,'const pos=[],uv=[];','const moving=j>=model.chairStart&&j<model.chairEnd;const pos=[],uv=[];')
    bvh=swap(bvh,'pos.push([data[t],data[t+1],data[t+2]])','pos.push(moving?chairVertex(data,t):[data[t],data[t+1],data[t+2]])')
    bvh=swap(bvh,'tris.push({lo,hi,','tris.push({moving,lo,hi,')
    bvh=swap(bvh,'build(tris.map((_,i)=>i));',"""const ids=tris.map((_,i)=>i);
 build(ids.filter(i=>!tris[i].moving));
 const seatRoot=build(ids.filter(i=>tris[i].moving));
 sg.uniform1i(sg.getUniformLocation(shellProgram,'seatRoot'),seatRoot);
 """)
    return """function installDesk(sg,shellProgram){
 const sub=(x,y)=>add(x,y,-1),mix=(x,y,k)=>linear(x,y,1-k,k);
 """+obj+"""
 const model=furniture(),data=model.data;
 const group=data.subarray(model.chairStart,model.chairEnd);
 prepareChair(group);
 const light=(name,v)=>sg.uniform3fv(sg.getUniformLocation(shellProgram,name),v);
 light('aim',unit(sub(model.aim,mix(model.emitterA,model.emitterB,.5))));
 light('barA',model.emitterA);light('barB',model.emitterB);light('shelfLight',model.shelfLight);
 sg.uniform1f(sg.getUniformLocation(shellProgram,'roomScale'),model.scale);
 """+bvh+"""
 const fixed=new Float32Array(data.length-group.length);
 fixed.set(data.subarray(0,model.chairStart));fixed.set(data.subarray(model.chairEnd),model.chairStart);
 floorContact(sg,shellProgram,fixed);
 floorContact(sg,shellProgram,group,true);
 sg.activeTexture(sg.TEXTURE0);
 const transform=placed;
 let minZ=Infinity,maxZ=-Infinity,maxR=0,minR=Infinity;
 for(let i=0;i<data.length;i+=12){
   const [x,y,z]=transform.world(rot([data[i],data[i+1],data[i+2]],-studioAngle));
   const r=Math.hypot(x,y);
   minZ=Math.min(minZ,z);maxZ=Math.max(maxZ,z);maxR=Math.max(maxR,r);minR=Math.min(minR,r);
 }
 return Object.freeze({seatRoot,chairTriangles:group.length/36,triangles:leaf.length,nodes:nodes.length,minZ,maxZ,minR,maxR});
}"""
def shaders():
    s=read(desk/'release-desk.frag')
    body=part(s,' vec4 node(int n)','vec3 deskColor(vec3 ro,vec3 rd)')
    body=body.replace('vec3 invD=1./rd;', 'vec3 invD=safeInverse(rd);')
    body=swap(body,'int sceneHit(vec3 ro','int meshHit(int base,vec3 ro')
    body=swap(body,'stack[0]=0','stack[0]=base')
    body=swap(body,'int id=sceneHit(world','int id=meshHit(0,world')
    mat=part(s,'vec4 surface=face(id+3)','in vec2 radialParam,meridianParam;in vec2 diskParam;uniform int entryPatch;')
    mat=mat.replace('material==11 || material==31','material==11')
    mat=mat[:mat.index('      if(material==31')] + mat[mat.index('    }\n    float key,shine;'):]
    mat=swap(mat,'if(dot(rd,N)>0.)','if(moving)N=deskAxes*transpose(seatAxes)*N;if(dot(rd,N)>0.)')
    mat=swap(mat,'float ambient=.26+.23*max(n.z,0.)+.18*bounced;',"""float ambient=.26+.23*max(n.z,0.)+.18*bounced;
    if(moving)ambient+=.22*(1.-bounced);""")
    return """uniform highp sampler2D nodes,tri,art;
uniform int seatRoot;
uniform mat3 seatAxes;
uniform float seatUnit,seatGap;
uniform vec3 seatOrigin;
uniform sampler2D seatContact;
uniform bool seatOn;
vec3 seatLocal(vec3 p){return seatAxes*(p-seatOrigin)/seatUnit;}
bool seatRay=false;
uniform mat3 deskAxes;
uniform vec3 deskAnchor;
uniform float deskUnit;
vec2 deskUV;
vec3 toLocal(vec3 p){return deskAxes*(p-deskAnchor)/deskUnit;}
vec3 safeInverse(vec3 d){return 1./mix(d,vec3(1.e-30),equal(d,vec3(0.)));}
"""+body+"""
vec3 shadeDesk(int id,vec3 world,vec3 rd,vec2 bary,bool moving){
 """+mat
def prop():
    path=here/'道具'
    s='/* '+read(path/'three-MIT.txt')+'\n'+read(path/'来源.md')+'\n*/\n'+read(here/'arcs.js')+'\n'+read(here/'picker.js')
    for tag,f in [('DATA','prop.bin'),('COLOR','color.webp'),('DETAIL','pbr.webp')]:
        s=swap(s,'/*PROP_'+tag+'*/',base64.b64encode((path/f).read_bytes()).decode())
    return s
def build():
    s=read(here/'room.html.in')
    for key,value in [('DESK_JS',read(here/'contact.js')+'\n'+assets()),('DESK_SHADER',shaders()),('TRACE',read(here/'trace.glsl')),('RENDER_API',read(here/'chair.js')+'\n'+prop()+'\n'+read(here/'film.js'))]:
        s=swap(s,'/*'+key+'*/',value)
    code=re.sub(r"'[a-zA-Z0-9+/=]{4096,}'","''",s)
    assert not re.search(r'openEnd|heightField|capZ|\bMID\b|\bLID\b|h\(z\)|末端开放|M\.(wall|floor)\b|/\*[A-Z_]+\*/|<script[^>]+src=',code)
    path=root/'Weyl-3+1D.html'
    path.write_text(s,'utf-8')
    print(path,len(s.encode('utf8')))
if __name__=='__main__':build()
