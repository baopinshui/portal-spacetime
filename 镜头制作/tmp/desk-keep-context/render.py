from pathlib import Path
import os,sys,cv2,numpy as np
base=Path(__file__).resolve().parent
os.chdir(base.parents[1])
src=Path('tmp/mat-sign/seam-audit')
out=Path('tmp/desk-keep-context')
def make(group):
    code=Path('tmp/seam-audit',group,'finish.py').read_text('utf-8-sig')
    code=code.replace('tmp/seam-audit/','tmp/desk-keep-context/').replace('tmp/desk-keep-context/props/','tmp/mat-sign/seam-audit/props/')
    code=code.replace("'-crf','16','-preset','veryfast'","'-crf','12','-g','60','-preset','fast'")
    if group=='curv':
        code=code.replace("im=cv2.imdecode(np.fromfile(D/f'f{k}.jpg',","im=cv2.imdecode(np.fromfile((D if k>=97 else Path('tmp/mat-sign/seam-audit/curv'))/f'f{k}.jpg',")
        code=code.replace('def compare(k):','''under=cv2.resize(cv2.GaussianBlur(cv2.resize(clean,(960,540),interpolation=cv2.INTER_AREA),(0,0),5.8),(1920,1080),interpolation=cv2.INTER_CUBIC)
under=cv2.convertScaleAbs(under,alpha=.65)
cv2.imwrite(str(D/'under.png'),under)
def compare(k):''').replace('im=np.empty_like(base);im[:]=BG','im=under.copy()')
    if group=='curv':
        code=code.replace('  im[300:756,x:x+810]=mix(im[300:756,x:x+810],img,amount)',"""  pane=cv2.copyMakeBorder(img,3,3,3,3,cv2.BORDER_CONSTANT,value=(255,255,255))
  area=im[297:759,x-3:x+813]
  area[:]=mix(area,pane,amount)""")
        assert 'pane=cv2' in code
        code=code.replace(' im=compare(k)',' im=compare(k)\n if k==529:cv2.imwrite(str(D/"last.png"),im);cv2.imwrite(str(D/"formula.png"),anno)')
    else:
        code=code[:code.index('v=cv2.VideoCapture(')]+"diagram=pic(d.parent/'curv/formula.png')\nlast=pic(d.parent/'curv/last.png')\n"+code[code.index('v.release()')+11:]
    if group=='band':
        code=code.replace("return pic(d/f'f{k}.jpg')","return pic((d if k<182 else Path('tmp/mat-sign/seam-audit/band'))/f'f{k}.jpg')")
    if group=='inset':
        code=code.replace('background=np.full((h,w,3),(26,22,19),np.uint8)',"background=pic(d.parent/'curv/under.png')")
    if 'proof' in sys.argv:
        code=code.split("if '--sample'")[0]
        ns={}
        exec(code,ns)
        for k in [238,529]:
            im=ns['frame'](k)
            cv2.imwrite(str(base/f'proof{k}.jpg'),cv2.resize(im,(896,504),interpolation=cv2.INTER_AREA),[1,95])
    else:
        exec(code,{'__name__':'__main__'})
if __name__=='__main__':
    for name in ('curv','inset','band') if 'proof' not in sys.argv else ['curv']:
        print(name,flush=True)
        make(name)
