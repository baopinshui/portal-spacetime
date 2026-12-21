from pathlib import Path
import re,cv2,shutil,json
d=Path('tmp/paper-grid');m=Path('剪辑/视频')
files=[('flash-fixed.mp4','paper-portal.mp4','paper-portal_双向网格与孔口修正.mp4',311,343,3240),('fold/fixed.mp4','第一节_折纸构造与孔内跟拍_舒缓版_接缝修正.mp4','第一节_折纸构造与孔内跟拍_经纬网格.mp4',8074,9198,1124),('observers/fixed.mp4','第一节_静态观者与三速同时出发.mp4','第一节_静态观者与三速同时出发_经纬网格.mp4',14382,14846,464)]
for path,old,new,a,b,count in files:
 p=d/path;v=cv2.VideoCapture(str(p));assert [round(v.get(i)) for i in (3,4,5,7)]==[1920,1080,60,count],p
 v.set(1,count-1);assert v.read()[0];v.release();assert not (m/new).exists() and (m/old).exists()
for path,old,new,*_ in files:shutil.copyfile(d/path,m/new)
r=Path('tmp/static-observers/link-speeds.jsx').read_text(encoding='utf-8-sig')
arr=[[old,new,a,b,0] for _,old,new,a,b,_ in files]
r=re.sub(r'var paths=.*?, media=',lambda m:'var paths='+json.dumps(arr,ensure_ascii=False)+', media=',r);(d/'link.jsx').write_text(r,encoding='utf-8-sig')
