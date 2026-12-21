from pathlib import Path
w=Path(__file__).resolve().parent
p=w/'prepare.py';s=p.read_text('utf8');s=s.replace("packdir=w/'packets'","packdir=w/'projected'").replace('u*.71','u*.32').replace('u*.045','u*.08').replace('u*.81','u*1.05').replace('u*.415','u*.20').replace('u*59','u*70')
a=s.index('def title():');b=s.index('def prepare():',a)
s=s[:a]+'''def title():
 S=2;img=Image.new('L',(1920*S,1080*S));d=ImageDraw.Draw(img)
 for txt,x,y,size in [('第七节',1165,360,37),('一切问题的解答',1162,421,58),('动态弯曲时空背景下的',1171,515,44),('相对论性有限元模拟',1205,582,45)]:
    font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',int(S*size))
    d.text((S*x,S*y),txt,fill=255,font=font,anchor='lt')
 d0=distance_transform_edt(np.asarray(img)<128);v=np.clip(1-d0/(2.2*S),0,1);v=v*v*(3-2*v)
 Image.fromarray(np.uint8(np.maximum(v,np.asarray(img)/255)*255)).resize((1920,1080),Image.Resampling.LANCZOS).save(w/'ink.png')

def node_id(r):
 ix=np.rint((r+.44)/.01375).astype(int)
 return (ix[...,0]*65+ix[...,1])*65+ix[...,2]

def material_anchor():
 from scipy.sparse import coo_matrix
 from scipy.sparse.csgraph import connected_components
 final=shots()[-1];t=final['t'];i=np.searchsorted(manifest['samples'],t)-1;h,a=unpack(i)
 sel=(a['charts']==1)&(a['fields'][:,0,2]<.5)
 ids=node_id(a['material'][sel,:3,:3]);n=65**3
 adjacency=coo_matrix((np.ones(ids.size,np.uint8),(ids.ravel(),np.roll(ids,1,axis=1).ravel())),shape=(n,n)).tocsr()
 _,components=connected_components(adjacency,directed=False)
 group=np.bincount(components[ids[:,0]]).argmax()
 refpos=np.full((n,3),np.nan)
 f=(t-h['start'])/(h['end']-h['start'])
 xyz=(1-f)*a['position'][sel,:3,:3]+f*a['position'][sel,3:,:3]
 refpos[ids]=xyz@newbase+O
 eye=np.array(final['q']);forward=unit(np.array(final['aim'])-eye);rr=unit(np.cross(forward,final['up']));uu=np.cross(rr,forward)
 delta=refpos-eye;depth=delta@forward
 k=1/(2*np.tan(np.deg2rad(final['fov'])/2))
 uv=np.stack([.5+k*(delta@rr)/depth,.5-(1920/1080)*k*(delta@uu)/depth],axis=1)
 print('Anchored vertices',np.isfinite(uv[:,0]).sum(),'main faces',(components[ids[:,0]]==group).sum(),flush=True)
 return np.nan_to_num(uv,nan=-2),components==group
''' +s[b:]
s=s.replace("last=26;","uv,main=material_anchor();last=26;")
s=s.replace("for ch in [0,1]:","""ids=node_id(ref)
     eligible=((a['charts']==1)&main[ids].all(1))
     a['fields'][:,:,3]*=eligible[:,None]
     a['material'][:,:3,:2]=uv[ids];a['material'][:,3:,:2]=uv[ids]
     for ch in [0,1]:""")
p.write_text(s,'utf8')
b=w/'build.py';s=b.read_text('utf8').replace('vec2(.5-attr.z/.88,.5-attr.y/.88)','attr.xy')
ix=s.index("old=json.loads")
s=s[:ix]+'''s=s.replace("solidColor=esPalette(stress,uSolidRange.x);","solidColor=chapterPalette(stress/uSolidRange.x);")
s=s.replace('uniform int uRimEnabled,uRimNodes',"""vec3 chapterPalette(float t){
 vec3 c0=vec3(107,175,208)/255.,c1=vec3(160,220,223)/255.,c2=vec3(251,223,145)/255.,c3=vec3(238,116,52)/255.,c4=vec3(181,12,32)/255.;
 float a=clamp(t,0.,1.)*4.;return a<1.?mix(c0,c1,a):a<2.?mix(c1,c2,a-1.):a<3.?mix(c2,c3,a-2.):mix(c3,c4,a-3.);
}
uniform int uRimEnabled,uRimNodes""")
s=s.replace('if(uDebug==1&&!singular',"""if(uDebug==0&&done&&!singular&&!failed&&solidNearest&&uRimEnabled!=0&&uSolidColor==1){
 vec3 hue=solidColor;float shade=.90+.10*abs(dot(normalize(solidNormal),normalize(vec3(-.4,.85,.3))));outColor=vec4(hue*shade,1.);return;
}
if(uDebug==1&&!singular""")
s=s.replace("if(fields.z>.5)solidColor=(uSolidColor==1||uSolidColor==2||uSolidColor==4)?esPalette(0.,uSolidColor==1?uSolidRange.x:uSolidRange.y):vec3(1.,.48,.12);","if(fields.z>.5)solidColor=chapterPalette(0.);")
s=s.replace('const label=p[1]>0;', 'const label=p[1]>0;')
s=s.replace("const ev=geometry.worldEvent(i,0,p),U=", """const owner=window.gelMounted?1-i:i,original=window.gelMounted?shotCfg.mouths[owner]:null;
      const ev=original?{q:original.center.map((x,j)=>x+p.reduce((v,c,k)=>v+c*original.basis[k][j],0)),time:0}:geometry.worldEvent(i,0,p),U=""")
s=s.replace("E=[[0,1,0,0],[0,0,1,0],[0,0,0,1]].map(v=>geometry.worldFour(i,v));","E=original?original.basis.map(e=>[0,...e]):[[0,1,0,0],[0,0,1,0],[0,0,0,1]].map(v=>geometry.worldFour(i,v));")
s=s.replace("style:label?i%2:2","style:label?owner%2:2")
''' +s[ix:]
b.write_text(s,'utf8')
p=w/'shot.js';s=p.read_text('utf8').replace("fetch('packets/'","fetch('projected/'").replace("await rimLoadScene(cfg,d)","window.gelMounted=true;await rimLoadScene(cfg,d)");p.write_text(s,'utf8')
