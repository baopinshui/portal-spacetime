from pathlib import Path
import sys,os,json,math,inspect
w=Path(__file__).resolve().parent
sys.path.insert(0,str(w.parent/'chapter-eight-rim-paper'))
import compose_rim as rim
import shotcut as sc
from compose_rim import e,Image,paste,ff,media,encoder,proof,np,cv2,draw_divider,prev
from math import pi,sin,cos,tan,radians
folder=Path('E:/传送门计算结果/凝胶三方向-20261117-190405/v3.3光线追踪场景')
cases=['法向入射','门外径向','门内径向']
manifests=[json.loads((folder/d/'result.material.json').read_text(encoding='utf8')) for d in cases]
if __name__=='__main__':
    (w/'original.glsl').write_text(sc.shader(),'utf8')
    for d in manifests:
        print(d.keys(),d['packets'][0],d['samples'][:10])
    print(sc.camera(950),sc.layout(950))
    print(inspect.getsource(sc.resolve)[:1250])
    print(inspect.getsource(encoder)[:850])
    rim.frame(743).resize((576,324)).save('prev.jpg')
    prev.frame(950).resize((576,324)).save('scene.jpg')
