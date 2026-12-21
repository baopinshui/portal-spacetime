from pathlib import Path
import subprocess,imageio_ffmpeg
import json,sys,cv2,numpy as np,gzip,struct,xml.etree.ElementTree as E
from PIL import Image,ImageDraw,ImageFont
from prepare import w,unpack,bases,centers,manifest
proj=w.parents[1]/'剪辑/传送门.prproj';before=w/'before.prproj'
video=proj.parent/'视频/第七节_凝胶断面推进与应力标题.mp4'
start,end=107826,108551
def verify_mesh():
 doc=json.loads((w/'manifest.json').read_text('utf8'))
 for i,p in enumerate(doc['packets']):assert p['prisms']==manifest['packets'][i]['prisms'] and p['roots']==manifest['packets'][i]['roots']
 dif=0
 for i in (0,15,25):
    h,a=unpack(i);b=gzip.decompress((w/'mesh-title'/doc['packets'][i]['file']).read_bytes());n=struct.unpack_from('<I',b,8)[0];header=json.loads(b[12:12+n])
    def field(k):
      v=header['arrays'][k];return np.frombuffer(b,offset=12+n+v['offset'],count=v['bytes']//4,dtype=v['dtype']).reshape(v['shape'])
    assert np.array_equal(field('fields')[:,:,:3],a['fields'][:,:,:3]);assert np.array_equal(field('labels'),a['labels'])
    assert np.array_equal(field('charts'),a['charts'])
    for c in (0,1):
     mask=a['charts']==c
     if mask.any():
      xyz=(a['position'][mask,:,:3]-manifest['physics']['mouths'][c]['center'])@bases[c]+centers[c];dif=max(dif,np.max(abs(xyz-field('position')[mask,:,:3])))
    assert np.array_equal(field('position')[a['charts']>=2],a['position'][a['charts']>=2])
 assert dif<3.e-6,dif
 print('Mesh and stress checked, maximum placement rounding',dif)
def pr(k):return Image.open(w/'program'/f'pr-{start+k}.png').convert('RGB')
def view(im):return np.asarray(im.crop((0,0,1920,930)).resize((480,233)),float)
def check_pr():
 sys.path.insert(0,str(w.parent/'chapter-six-intuition'));from captions import captions
 src=(w.parent/'chapter-six-intuition/verify.py').read_text('utf8');ns=dict(gzip=gzip,E=E);exec(src[src.index('def track_rows'):src.index('def rgb(')],ns)
 assert ns['track_rows'](before)==ns['track_rows'](proj);assert captions(before)==captions(proj)
 cap=cv2.VideoCapture(str(video));assert [cap.get(i) for i in (3,4,5,7)]==[1920,1080,60,725]
 es=[]
 for k in (0,60,190,270,344,420,477,518,724):
    cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-ss',f'{k/60:.9f}','-i',str(video),'-frames:v','1','-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc','-f','rawvideo','-pix_fmt','rgb24','pipe:1']
    im=np.frombuffer(subprocess.check_output(cmd),np.uint8).reshape(1080,1920,3)
    es.append(abs(view(pr(k))-view(Image.fromarray(im))).mean())
 cap.release();assert max(es)<7,es
 seam=abs(view(pr(-1))-view(pr(0))).mean();assert seam<2,seam
 pose=json.loads((w/'poses.json').read_text());assert np.max(abs(np.array(pose[37]['bases'])[:,2,1]))<1e-10
 m=np.array(Image.open(w/'mask/f0540.png').convert('RGB'),int);occupancy=((m[:,:,1]>m[:,:,0]+80)&(m[:,:,1]>m[:,:,2]+80)).mean()
 assert occupancy>.90
 # Keep real foreground occlusion. Check primary faces in the final PR frame
 # and verify visible text in all four lines at the requested larger sizes.
 mask=np.array(Image.open(w/'ink.png'))>225
 rgb=np.asarray(pr(724),float);red=((rgb[:,:,0]>110)&(rgb[:,:,0]>rgb[:,:,2]*1.6)&(rgb[:,:,0]>rgb[:,:,1]*1.5)).astype('uint8')
 red=cv2.dilate(red,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(23,23)))>0
 rows=json.loads((w/'layout.json').read_text());observed=[]
 for txt,x,y,size in rows:
    r=red[y:y+size,x:x+size*len(txt)];a=mask[y:y+size,x:x+size*len(txt)];observed.append(float(r[a].mean()))
 assert min(observed)>.77,observed
 print('PR sample errors',es,'join',seam,'end cut coverage',occupancy,'four line visibility',observed)
 def tc(f):return f'00:{f//3600:02}:{f//60%60:02}:{f%60:02}'
 sheet=Image.new('RGB',(1440,600),'#161a21');d=ImageDraw.Draw(sheet);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
 for i,(k,label) in enumerate([(0,'接上一镜'),(190,'A 门竖直'),(270,'法向入射'),(344,'断面露出'),(420,'推近'),(724,'第七节')]):
    x=i%3*480;y=i//3*300;sheet.paste(pr(k).resize((480,270),Image.Resampling.LANCZOS),(x,y));d.text((x+7,y+271),tc(start+k)+'   '+label,font=font,fill='#e4e9ed')
 sheet.save(w/'第七节转场_PR实帧.jpg',quality=95);pr(724).save(w/'第七节断面标题_PR实帧.jpg',quality=96)
if __name__=='__main__':
 verify_mesh()
 if '--mesh' not in sys.argv:check_pr()
