from pathlib import Path
d=Path('tmp/desk-halves');old=Path('tmp/desk-insert')
s=(old/'finish.py').read_text(encoding='utf-8-sig').replace("d=Path('tmp/desk-insert');","d=Path('tmp/desk-halves');source=Path('tmp/desk-insert');")
a=s.index("desk=pic(");b=s.index('shadowCache={}',a)
s=s[:a]+'''# Sample the unobstructed deep-green mat from the previous inset. Use only
# that material behind the video, including its upper border and corners.
approved=cv2.VideoCapture(str(source/'insert.mp4'));approved.set(1,170);ok,plate=approved.read();assert ok;approved.release()
def sample(x,y):
 return np.median(plate[y-15:y+16,x-15:x+16],axis=(0,1))
topLeft,topRight=sample(48,690),sample(1870,690)
bottomLeft,bottomRight=sample(80,1020),sample(1810,1020)
corners=np.array([[topLeft,topRight],[bottomLeft,bottomRight]],dtype=np.float32)
blur=cv2.resize(corners,(w,h),interpolation=cv2.INTER_LINEAR).round().astype(np.uint8)
clean=pic(d/'f80.jpg')
'''+s[b:]
s=s.replace("src=pic(d/f'view","src=pic(source/f'view")
a=s.index(' if k<91:');b=s.index('def encode',a)
s=s[:a]+''' if k<80:
  return mix(diagram,clean,smooth(12,85,k+5))
 return pic(d/f'f{k}.jpg')
'''+s[b:]
(d/'finish.py').write_text(s,encoding='utf8')
