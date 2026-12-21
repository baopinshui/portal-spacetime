from pathlib import Path
import sys
work=Path(__file__).resolve().parent;tmp=work.parent
sys.path.insert(0,str(tmp/'chapter-eight-born-rigid'))
import scene as fig
from prepare import *
def frameat(p,f):
    raw=sp.check_output([ff,'-v','error','-ss',str(f/60),'-i',p,'-frames:v','1','-vf','scale=576:324:flags=lanczos','-pix_fmt','rgb24','-f','rawvideo','-'])
    return Image.frombytes('RGB',(576,324),raw)
if __name__=='__main__':
    mat=Image.new('RGB',(1152,1296))
    for i,(name,f) in enumerate([('第六节_三只指针钟的走时差.mp4',130),('第七节_匀加速双门与重力对照.mp4',300),('第七节_门框门面曲率与薄层极限.mp4',150),('第七节_翻转门面压强与薄层极限.mp4',120),('第一节_门面与门框能动张量_静能色标.mp4',60),('第八节_等距描出第二条世界线.mp4',277)]):
        try:pic=frameat(media/name,f)
        except:pic=frameat(media/name,0)
        mat.paste(pic,(576*(i%2),324*(i//2)))
    for i,f in enumerate(['full0.jpg','full3.jpg']):mat.paste(Image.open(tmp/'rindler-scene-lock'/f).resize((576,324)),(576*i,972))
    mat.save('reference.jpg',quality=94)
    doc=json.loads((root/'剪辑/分镜/无限下落/第七节_无限下落_上下门初态.scene.json').read_text('utf8'))
    print(doc['params'],[o['center'] for o in doc['mouths'][:2]])
