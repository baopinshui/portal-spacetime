from pathlib import Path
import json,shutil
d=Path('tmp/chapter-five-acceleration')
m=d.parent/'chapter-five-motion-history';f=d.parent/'chapter-five-embedding-front';c=d.parent/'chapter-five-comoving-charts'
p=c/'shot.js';s=p.read_text('utf8').replace('const glow=ctx.createLinearGradient(0,0,0,377);','const depth=form>0?377:330;\n      const glow=ctx.createLinearGradient(0,0,0,depth);').replace('ctx.fillRect(side*960,0,960,377)','ctx.fillRect(side*960,0,960,depth)');p.write_text(s,'utf8')
(d/'delivery').mkdir(exist_ok=True)
shutil.copyfile(f/'scene.html',d/'scene.html');shutil.copyfile(m/'render.cjs',d/'render.cjs')
for i in range(1521,1723):
 shutil.copyfile(f/'delivery'/f'f{i-1458:04d}.jpg',d/'delivery'/f'f{i:04d}.jpg')
rows=[]
mt=['第五节_外部系中的门运动参数_大字暗边','第五节_划去运动历史与加速度提示_右下提示','第五节_移除右下提示与双门对称','第五节_构建非惯性门与度规','第五节_待定的度规函数_同行问号','第五节_二维门嵌入面重现与桌前绕转']
ct=['第五节_两端瞬时共动系','第五节_共转度规与零角速度对照','第五节_两门坐标对齐_贴合']
for orig,origin,cuts,names in [(d,64586,[64785,64998,65289,65553,65805,66044,66309],mt),(c,71188,[71188,71453,71809,72113],ct)]:
 clips=[]
 for a,b,n in zip(cuts,cuts[1:],names):
  new=n+'_含平动加速度'
  clips.append((a-origin,b-a,new));rows.append([a,b,n,new])
 enc=(m/'encode.py').read_text('utf8');i=enc.index('assert sorted(');j=enc.index('for first, length, title in clips:',i)
 (orig/'encode-accel.py').write_text(enc[:i]+'clips = '+repr(clips)+'\n'+enc[j:],'utf8')
(d/'clips.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
