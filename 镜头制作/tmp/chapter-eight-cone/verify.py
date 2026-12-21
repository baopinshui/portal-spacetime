from finish import *
from collections import Counter
os.chdir(root)
sys.path.insert(0,str(d.parent/'chapter-eight-mc-transition'))
from base import contents,video_row,captions,pr
before=d/'before.prproj'
after,old=contents(pr),contents(before)
assert after-old==Counter(video_row(0,l,r,n) for l,r,n in rows),list((after-old).items())[:6]
assert old-after==Counter([video_row(0,124272,124615,'第八节_不可能的_延续答案桌面.mp4')]),list((old-after).items())[:6]
assert captions(pr)==captions(before)
print('matched captions',len(captions(pr)),'old/new track items',sum(old.values()),sum(after.values()))
for a,b in [(124271,124272),(124614,124615),(124905,124906),(125170,125171),(124304,124304),(125171,125171)]:
    def val(n,k):return still(d/f'orig-{k}.png' if n=='orig' else d/'readback'/f'{k}.png')[:965]
    dif=cv2.absdiff(val(('orig' if a==b else 'final'),a),val('final',b))
    print('cut',a,b,'MAE',round(float(dif.mean()),4),'99.9%',np.percentile(dif,99.9))
