from audit import *
from functools import lru_cache
sys.path.insert(0,str(w.parent/'film-parameter-overlay'));from make import state,pixels
def act(n):return next((x for x in m if x['a']<=n<x['b']),None)
@lru_cache(300)
def masks(i,view):
 box=(0,0,1920,1080); added=[(*v[:-1],tuple((*line,0) for line in v[-1])) for v in view];im=pixels(added,box)
 actual=np.array(im.getchannel('A').resize((480,270)))>20
 return cv2.dilate(actual.astype(np.uint8),np.ones((5,5),np.uint8)).astype(bool)
def panel(n):
 h=act(n)
 if not h:return np.zeros((270,480),bool)
 i=h['i'];k=n-base[i]['a'];return masks(i,tuple(state(i,k)))
def get(r):
 ns=list(range(r['a'],r['b'],30))
 if r['path'].lower().endswith('.png'):
  im=Image.open(r['path']).convert('RGBA')
  loc=r['effects'][1][1][0][1] or [.5,.5]
  lay=Image.new('RGBA',(1920,1080));lay.paste(im,(round(1920*loc[0]-im.width/2),round(1080*loc[1]-im.height/2)))
  ims=[np.asarray(lay.resize((480,270)))]*len(ns)
 else:
  if not r['path'].lower().endswith('.mov'):return
  args=[ff,'-v','error','-threads','1','-i',r['path'],'-vf',"select=not(mod(n\\,30)),scale=480:270",'-fps_mode','passthrough','-pix_fmt','rgba','-f','rawvideo','-']
  out=sp.check_output(args);nframe=len(out)//(480*270*4);ims=np.frombuffer(out,np.uint8).reshape(nframe,270,480,4)
  ims=[ims[min(nframe-1,round((n-r['a'])*(r['op']-r['ip'])/(r['b']-r['a'])/30))] for n in ns]
 counts=[];sample=[]
 for n,im in zip(ns,ims):
  alpha=im[:,:,3].astype(float)/255;rgb=im[:,:,:3];col=rgb.max(axis=2);val=(col*alpha>20) & (alpha>.09)
  hud=panel(n);cnt=int((val & hud).sum());counts.append(cnt)
  if len(sample)<1 or n in [ns[int(x*(len(ns)-1))] for x in [.18,.38,.58,.82,1]]:
   img=np.uint8(rgb*alpha[:,:,None]+(1-alpha[:,:,None])*54)
   hcol=img[hud].astype(float);img[hud]=hcol*.50+np.array([0,125,103])*.5
   vis=Image.fromarray(img).resize((264,149));d=ImageDraw.Draw(vis);d.text((3,134),tc(n)+' '+str(cnt),font=font,fill='white',stroke_width=1,stroke_fill='black');sample.append(vis)
 name=str(r['a']);(w/(name+'.json')).write_text(json.dumps(list(zip(ns,counts))),encoding='utf8')
 q=Image.new('RGB',(6*264,171),'#212121');d=ImageDraw.Draw(q);d.text((1,0),name+' '+r['name'],font=font,fill='white')
 for i,v in enumerate(sample):q.paste(v,(i*264,20))
 q.save(w/(name+'.jpg'),quality=91)
 return q, r['a'], max(counts), r['name']
if __name__=='__main__':
 res=[]
 with ThreadPoolExecutor(3) as pool:
  for item in pool.map(get,sorted(fg,key=lambda z:z['a'])):
   if item:res.append(item);print(item[1:],flush=True)
 for i in range(0,len(res),6):
  pic=Image.new('RGB',(1584,171*min(6,len(res)-i)))
  for j,item in enumerate(res[i:i+6]):pic.paste(item[0],(0,171*j))
  pic.save(w/('front%02d.jpg'%i),quality=93)

