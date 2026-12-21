from pathlib import Path
import cv2,numpy as np,json,gzip,xml.etree.ElementTree as E,struct,sys,subprocess,imageio_ffmpeg
from PIL import Image,ImageDraw,ImageFont
from plan import w,gel
prj=w.parents[1]/'剪辑/传送门.prproj';shared=w.parent/'chapter-six-intuition';sys.path.insert(0,str(shared));from captions import captions
T=4233600000;p0=107400
clips=[('第六节_双门竖直环绕与俯冲准备.mp4',107400,107826),('第七节_俯冲切入与材料坐标标题.mp4',107826,108551),('第七节_凝胶飞远与回望空门.mp4',108551,108907)]
poses=json.loads((w/'poses.json').read_text())
expected=gel.material_uv(poses[946]).astype('f4')
for i in [15,22,24,25,27,40,58]:
 h,src=gel.unpack(i);f=w/'mesh-title'/gel.manifest['packets'][i]['file'];data=gzip.decompress(f.read_bytes());n=struct.unpack_from('<I',data,8)[0];meta=json.loads(data[12:12+n]);v=meta['arrays']['material']
 ref=np.frombuffer(data,offset=12+n+v['offset'],count=v['bytes']//4,dtype=v['dtype']).reshape(v['shape'])
 sel=(src['charts']==1)&(src['fields'][:,0,2]<.5)
 ids=gel.node_id(src['material'][sel,:3,:3]);assert np.array_equal(ref[sel,:3,:3],expected[ids]) and np.array_equal(ref[sel,:3,:3],ref[sel,3:,:3])
source=(w/'shot.html').read_text('utf8');assert 'reference=mix(attr.xyz,point.xyz' not in source and 'vec3 reference=attr.xyz;' in source
src=(shared/'verify.py').read_text('utf8');ns=dict(gzip=gzip,E=E);exec(src[src.index('def track_rows'):src.index('def rgb(')],ns)
after=ns['track_rows'](prj);after.remove(('传送门','VideoClipTrack','0','ClipItems',108551*T,108907*T));assert after==ns['track_rows'](w/'before.prproj')
assert captions(prj)==captions(w/'before.prproj')
for name,start,end in clips:
 cap=cv2.VideoCapture(str(prj.parent/'视频'/name));assert [cap.get(i) for i in [3,4,5,7]]==[1920,1080,60,end-start];cap.release()
def view(im):return np.asarray(im.crop((0,0,1920,938)).resize((480,235)),float)
errors=[]
for p in sorted((w/'program').glob('pr-*.png')):
 k=int(p.stem[3:]);name,start,end=next(row for row in clips if row[1]<=k<row[2]);ff=[imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-ss',f'{(k-start)/60:.9f}','-i',str(prj.parent/'视频'/name),'-frames:v','1','-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc','-f','rawvideo','-pix_fmt','rgb24','pipe:1']
 decoded=np.frombuffer(subprocess.check_output(ff),np.uint8).reshape(1080,1920,3);delta=abs(view(Image.open(p).convert('RGB'))-view(Image.fromarray(decoded))).mean();errors.append((k,delta))
assert max(e[1] for e in errors)<5,errors
def pr(k):return Image.open(w/'program'/f'pr-{k}.png').convert('RGB')
seam1=abs(view(pr(107825))-view(pr(107826))).mean();seam2=abs(view(pr(108550))-view(pr(108551))).mean();assert seam1<5 and seam2<1.5,(seam1,seam2)
clean=np.asarray(Image.open(w/'clean/f1506.png').convert('RGB'),int);end=np.asarray(Image.open(w/'depart/f1506.png').convert('RGB'),int)
# Static room-only control at the same time, compared across the door itself.
Y,X=np.indices(end.shape[:2]);disk=((X-960)/470)**2+((Y-560)/485)**2<1
diff=np.max(abs(clean-end),axis=2);print('Clean A disk fraction',((diff<=3)&disk).sum()/disk.sum(),'max visible colour difference',np.max(diff[disk]))
def tc(f):return f'00:{f//3600:02}:{f//60%60:02}:{f%60:02}'
ks=[(107782,'虚化背景 · 门已摆正'),(107918,'俯冲到 A 门 · 正在切开'),(108329,'断面推近 · 标题随材料运动'),(108655,'凝胶离开'),(108711,'目送方块飞远'),(108906,'回望 A 门')]
im=Image.new('RGB',(1440,600),'#171b20');d=ImageDraw.Draw(im);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
for i,(k,label) in enumerate(ks):
 x=480*(i%3);y=300*(i//3);im.paste(pr(k).resize((480,270),Image.Resampling.LANCZOS),(x,y));d.text((x+7,y+273),tc(k)+'    '+label,font=font,fill='white')
im.save(w/'俯冲切入与回望_PR实帧.jpg',quality=95)
print('PR to 709 master',round(max(e[1] for e in errors),3),'joins',round(seam1,3),round(seam2,3),'cut',poses[518]['t'],'end',tc(108907))
