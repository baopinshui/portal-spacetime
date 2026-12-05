from pathlib import Path
from struct import unpack_from
tmp=Path('tmp')
good=(tmp/'follow-native-check.mp4').read_bytes()
p=good.index(b'avcC')+4
x=p+6
cfg=[]
for j in range(good[p+5]&31):
 n=int.from_bytes(good[x:x+2],'big');x+=2;cfg.append(good[x:x+n]);x+=n
k=good[x];x+=1
for j in range(k):
 n=int.from_bytes(good[x:x+2],'big');x+=2;cfg.append(good[x:x+n]);x+=n
part=(tmp/'follow-full-1080.mp4').read_bytes(); off=part.index(b'mdat')+4
count=0
with (tmp/'follow-recovered.h264').open('wb') as sink:
 for h in cfg:sink.write(b'\x00\x00\x00\x01'+h)
 while off+4<=len(part):
  n=int.from_bytes(part[off:off+4],'big');off+=4
  if not (0<n<=len(part)-off):break
  nal=part[off:off+n]
  if nal[0]&31 in [1,5]:count+=1
  sink.write(b'\x00\x00\x00\x01'+nal);off+=n
print('Recovered coded pictures',count)
