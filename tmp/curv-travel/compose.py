from pathlib import Path
d=Path('tmp/curv-travel')
s=(Path('tmp/desk-curvatures')/'draw.py').read_text(encoding='utf-8-sig').replace("D=Path('tmp/desk-curvatures')","D=Path('tmp/curv-travel')")
a=s.index('# View from inside');b=s.index('textrow(base,',a)
s=s[:a]+'''# Project the annotation through the locked WebGL camera. The selected rim
# is the right-hand cap and adjacent straight side in desk coordinates.
direction=np.array([.21,.94,.53]);direction/=np.linalg.norm(direction)
right_axis=np.cross(-direction,z);right_axis/=np.linalg.norm(right_axis)
up_axis=np.cross(right_axis,-direction)
def project(p):
 q=.5*(np.array(p)*[-1,1,1]-[.68,-.55,-.095])
 scale=(540/math.tan(18*rad))/(2.58-q@direction)
 return np.stack((960+scale*(q@right_axis),540-scale*(q@up_axis)),axis=-1)
def surfline(uvals,tvals):return project([pos(u,t) for u,t in zip(uvals,tvals)])
def plate(k):
 im=cv2.imdecode(np.fromfile(D/f'f{k}.jpg',dtype=np.uint8),1);assert im is not None;return im
clean=plate(162)
base=clean.copy()
'''+s[b:]
a=s.index('prev=capture');b=s.index('source=Path(',a);s=s[:a]+s[b:]
a=s.index(' if k<253:',s.index('def frame(k):'));b=s.index(' im=compare(k)',a)
s=s[:a]+''' if k<253:
  im=plate(k) if k<162 else clean
  if k<124:return im
  # Add titles and strokes only. The photographed mesh stays in the same pixels.
  return np.clip(im.astype(np.int16)+headDelta*smooth(124,147,k)+markDelta*smooth(139,163,k),0,255).astype('uint8') if k<163 else anno
'''+s[b:]
s=s.replace('def frame(k):','headDelta=base.astype(np.int16)-clean\nmarkDelta=anno.astype(np.int16)-base\ndef frame(k):')
s=s.replace('note(left,756,-93','note(left,818,-154').replace('note(right,756','note(right,790')
(d/'finish.py').write_text(s,encoding='utf8')


