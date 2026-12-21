from pathlib import Path
from PIL import Image,ImageDraw
import cv2
p=Path("tmp/portal-3d-metric")
files=[next(Path("剪辑/视频").rglob("第二节_双门与R_a_h滑条.mp4")), next(Path("剪辑/视频").rglob("第二节_薄门面与固有长度_翻纸环绕.mp4"))]
for k,(file,frames) in enumerate(zip(files,[[0,130,196,297,390,502],[264,340,365,385,400,420]])):
 v=cv2.VideoCapture(str(file));sheet=Image.new('RGB',(900,338*2))
 for j,n in enumerate(frames):
  v.set(0 if False else cv2.CAP_PROP_POS_FRAMES,n);ok,f=v.read();assert ok
  i=Image.fromarray(cv2.cvtColor(f,cv2.COLOR_BGR2RGB));i.save(p/f'src{k}_{n}.jpg');small=i.resize((450,253));sheet.paste(small,((j%2)*450,(j//2)*225))
 sheet.save(p/f'sheet{k}.jpg')
