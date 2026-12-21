from prepare import *
from collections import Counter
import xml.etree.ElementTree as ET
import gzip
sys.path.insert(0,str(root.parent/'chapter-six-intuition'))
from captions import captions
project=media.parent/'传送门.prproj'
prior=root/'炸墙写入前.prproj'
code=(root.parent/'chapter-seven-gravity-orbit/verify.py').read_text('utf8')
exec(code[code.index('def contents'):code.index('def alpha')])
def verify():
    before,after=contents(prior),contents(project)
    print('removed',before-after,'inserted',after-before)
    assert before-after==Counter([video_row(0,122743,124029,edit.bg),video_row(1,123652,123919,'第八节_胡闹广相闪变传送门.mov'),video_row(2,123403,123641,edit.punct)])
    assert after-before==Counter([video_row(0,122743,123627,edit.bg)]+[video_row(v,a,b,n) for (v,a,b),n in zip(ranges,names)])
    assert captions(prior)==captions(project)
    print('all captions identical',len(captions(prior)), 'all other timeline events identical',sum((before&after).values()))
    tree=ET.fromstring(gzip.decompress(project.read_bytes()))
    actual=[item.text for item in tree.iter('ActualMediaFilePath') if item.text]
    for n in names: assert str(media/n) in actual and (media/n).is_file()
    assert not [s for s in actual if '分镜墙炸开_预览' in s or '标题撞墙_零重力' in s]
    print('project links OK')
def frames():
    pics={int(f.stem.split('-')[1]):f for f in root.glob('live-*.png')}
    assert len(pics)==18
    imgs=[];deltas=[]
    for f,im in enumerate(edit.decode(preview,0,short_out-short_in,(640,360)),short_in):
        if f not in pics:continue
        shot=cv2.imdecode(np.fromfile(pics[f],np.uint8),cv2.IMREAD_COLOR)
        assert shot.shape==(1080,1920,3)
        shot=cv2.resize(shot,(640,360),interpolation=cv2.INTER_AREA)
        diff=cv2.absdiff(im,shot)
        print(f,round(diff[:325].mean(),3),round(diff[325:].mean(),3))
        imgs.append(cv2.resize(shot,(400,225),interpolation=cv2.INTER_AREA))
        deltas.append(diff[:325].mean())
    save(root/'Premiere核对.jpg',np.vstack([np.hstack(imgs[i:i+3]) for i in range(0,18,3)]))
    assert max(deltas)<6
if __name__=='__main__':
    frames()
    verify()
