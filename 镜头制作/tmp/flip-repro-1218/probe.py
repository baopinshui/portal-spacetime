from pathlib import Path
import sys,os,hashlib,shutil,subprocess as sp,json
import numpy as np,cv2 as cv
W=Path(__file__).resolve().parent
shots=[
('local-choice','full',2973,3290,[2973,3132,3289]),
('rim-speed/axial','master',0,550,[0,275,549]),
('rim-split','full',0,657,[0,576,656]),
('horizon-flight','full',0,702,[0,351,701]),
('horizon-blur','full',0,883,[0,441,882]),
('blue-end','final-frames',0,1372,[0,686,1277,1371])]
def run():
    stats=[]
    for name,sub,start,end,frames in shots:
        base=W.parent/('chapter-six-'+name)
        home=W/name if name!='rim-split' else W
        home.mkdir(exist_ok=True,parents=True)
        assert all((base/sub/f'f{i:04}.jpg').is_file() for i in range(start,end))
        runner,src=('master.cjs','master.html') if name=='blue-end' else ('render.cjs','scene.html')
        for file in [runner,src]:
            if not (home/file).exists():shutil.copyfile(base/file,home/file)
        if not all((home/'repro'/f'f{i:04}.jpg').exists() for i in frames):
            sp.run(['node',runner,'repro','--frames='+','.join(map(str,frames))],cwd=home,check=True,timeout=90)
        for i in frames:
            new=home/'repro'/f'f{i:04}.jpg'
            old=base/sub/new.name
            im=cv.imread(str(new)); ref=cv.imread(str(old))
            assert im.shape==ref.shape==(1080,1920,3)
            same=new.read_bytes()==old.read_bytes()
            stats.append(dict(shot=name,index=i,identical=same,avg_abs=float(cv.absdiff(im,ref).mean()),cached=str(old),render=str(new)))
        print(name,end-start,[(q['index'],q['identical'],round(q['avg_abs'],5)) for q in stats if q['shot']==name],flush=True)
    print(sum(q['identical'] for q in stats),'/',len(stats),'matching, cache files',sum(t-s for name,folder,s,t,frames in shots))
    (W/'audit.json').write_text(json.dumps(stats,indent=2,ensure_ascii=False),'utf8')
if __name__=='__main__':run()
