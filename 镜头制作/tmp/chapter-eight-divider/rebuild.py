from pathlib import Path
import sys
base=Path(__file__).resolve().parent
prior_dir=base.parent/'chapter-eight-curvature-clock'
sys.path.insert(0,str(prior_dir))
from compose_shot import *
work=base

from encode import encode,proof
export=work/'export';export.mkdir(exist_ok=True)
preview=work/'重力双门_统一分割线.mp4'
def render():
    assert abs(rate-fig.Q/fig.R)<1.e-10
    assert np.array_equal(np.array(frame(-slide)),fig.frame(fig.n-1))
    assert arrival(0)==.5 and arrival(slide)==1.
    for a,b,name,_,v in rows:
        path=export/name
        if not path.exists():
            with encode(path) as out:
                hold=None
                for k in range(a-cut,b-cut):
                    if k==54:hold=frame(k).tobytes()
                    pic=hold if 54<=k<clock else frame(k).tobytes()
                    out.write(pic)
        proof(path,b-a)
    concat=export/'join.txt'
    concat.write_text(''.join("file '"+r[2]+"'\n" for r in rows),'utf8')
    sp.run([ff,'-v','error','-y','-f','concat','-safe','0','-i',concat,'-c','copy','-movflags','+faststart',preview],check=True)
    proof(preview,end-start)
    (work/'edits.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
if __name__=='__main__':render()
