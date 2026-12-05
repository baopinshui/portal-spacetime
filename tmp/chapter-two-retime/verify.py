import cv2, numpy as np
from pathlib import Path
d=Path('tmp/chapter-two-retime')
media=Path('剪辑/视频')
paths=[next(media.glob('*从二维到三维_章节标题_60p.mp4')), d/'lead.mp4',next(media.glob('*四维嵌入与传送门连续变形.mp4')),d/'return.mp4']
last=None
for p,count in zip(paths,[297,269,510,120]):
 c=cv2.VideoCapture(str(p)); assert c.isOpened(),p
 assert (c.get(3),c.get(4),c.get(5),c.get(7))==(1920,1080,60,count),(p,c.get(7))
 ok,start=c.read(); assert ok
 if last is not None:
  diff=np.mean(np.abs(start.astype('float32')-last))
  print(p.name,'join MAE',round(float(diff),3));assert diff<3
 c.set(1,count-1);ok,last=c.read();assert ok;c.release()
