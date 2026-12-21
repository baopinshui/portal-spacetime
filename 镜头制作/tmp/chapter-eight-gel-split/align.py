from base_gel import *
import time,importlib.util
old=w.parent/'chapter-eight-gel-impact'
up=w.parent/'chapter-eight-upright'
def module(path,name):
 spec=importlib.util.spec_from_file_location(name,path)
 obj=importlib.util.module_from_spec(spec);spec.loader.exec_module(obj)
 return obj
upright=module(up/'finish.py','upright_ink')
upright.raw=up/'raw'
upright.last=w.parent/'chapter-eight-fall-eye'
upright.thickness=lambda k:.3*(1-e(k,262,337))
def aligned(s):
 a=s.index('void enter(')
 # Separate the gluing map from the physical orientation of the name plates.
 s=s[:a]+'''uniform mat3 Bframe;
vec3 fromGate(int m,vec3 v){return v*(m==0?Arot:Bframe);}
vec3 intoGate(int m,vec3 v){return (m==0?Arot:Bframe)*v;}
'''+s[a:].replace('toCommon(','fromGate(').replace('toWorld(','intoGate(')
 return s.replace('vec3 center=vec3(-2.,0.,(m==0?blockZ','vec3 center=vec3(m==0?-2.:2.,0.,(m==0?blockZ').replace('vec3 basis=m==0?vec3(1.):vec3(1.,-1.,-1.)','vec3 basis=m==0?vec3(1.):vec3(-1.,1.,-1.)')
def gluing(k):
 b=sc.layout(k)[3]
 phi=pi*e(k,131,237)
 z=np.array([[cos(phi),-sin(phi),0.],[sin(phi),cos(phi),0.],[0.,0.,1.]])
 return b@z if k<237 else np.diag([-1.,1.,1.])
def portalCam(scale):
 original=sc.shader
 sc.shader=lambda:aligned(original())
 try:cam=sc.Camera(scale)
 finally:sc.shader=original
 return cam
def render(cam,k):
 cam.p['Bframe'].write(gluing(k).T.astype('f4').tobytes())
 return cam.frame(k)
def plate(cam,k):
 if k<131:return upright.frame(k),[0,0,1,1]
 if k<230 and cam.scale==2:
    a,s1=render(cam,k-.12)
    b,s2=render(cam,k+.12)
    rgb,st=cv2.addWeighted(a,.5,b,.5,0.),np.maximum(s1,s2)
 else:rgb,st=render(cam,k)
 im=Image.fromarray(rgb)
 if k<252:upright.header(im,k)
 else:prev.header(im,k)
 return im,st
def addDesk(im,k):
 j=k-789
 if j<0:return im
 if j>=62:return rim.desk(j).copy()
 x=round(1920*e(j,0,62))
 im.paste(im.crop((x,0,1920,1080)),(0,0))
 im.paste(rim.desk(j),(1920-x,0));draw_divider(im,1920-x,j,exit_frame=62)
 return im
def rowsFrom(p):return json.loads((p/'edits.json').read_text('utf8'))
rows=[rowsFrom(up)[0]]+rowsFrom(sc.work)+rowsFrom(rim.w)[:1]+rowsFrom(old)
names=['双门归位_上下对齐','零厚切开_上下对齐','门框恢复_上下对齐','桌面右推_上下对齐','回到门框_上下对齐','门框测厚_上下对齐','凝胶来向_应力','凝胶跟拍_应力分屏','凝胶法向_俯视断面','凝胶门外径向_俯视断面','凝胶门内径向_俯视断面']
edits=[[r[0],r[1],r[3 if i<3 else 2],'第八节_'+names[i]+'.mp4',int(i==3)] for i,r in enumerate(rows)]
def check():
 cam=portalCam(1)
 keys=[80,140,186,217,246,302,370,450,490,507,540,573,613,735,802]
 sheet=Image.new('RGB',(1440,270*5))
 for i,k in enumerate(keys):
    im,st=plate(cam,k)
    print(k,st,flush=True)
    sheet.paste(addDesk(im,k).resize((480,270)),(i%3*480,i//3*270))
 sheet.save('align.jpg',quality=94)
def make():
 cam=portalCam(2)
 now=time.time()
 for idx,(l,r,_,name,tr) in enumerate(edits[:4]):
    if (w/name).exists():proof(w/name,r-l,(1920,1080));continue
    with encoder(w/name,r-l) as enc,open(w/f'log{idx}.csv','w') as log:
        for k in range(l-134287,r-134287):
            if tr:
                im=Image.open(w/f'bridge{k}.png') if k<851 else None
                im=addDesk(im,k);st=[0.,0.,1.,1.]
            else:
                im,st=plate(cam,k)
                if 789<=k<851:im.save(w/f'bridge{k}.png',compress_level=1)
            print(k,*st,sep=',',file=log)
            enc.write(im.tobytes())
            if k%100==0:print(k,time.time()-now,flush=True)
if __name__=='__main__':
 if 'check' in sys.argv:check()
 else:make()
