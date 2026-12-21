from pathlib import Path
import shutil,os
here=Path(__file__).resolve().parent
base=here.parent/'mat-sign/seam-audit'
for group,start,end in [('curv',97,163),('band',80,182)]:
    d=here/group;d.mkdir(exist_ok=True)
    s=base/group
    shutil.copyfile(s/'desk.html',d/'desk.html')
    js=(s/'scene.js').read_text('utf-8-sig')
    if group=='curv':
        js=js.replace('const hide=ease(97,142,k);','const hide=.70*ease(97,142,k);').replace('if(hide<1){','state.gridStrength=ease(133,162,k);if(hide<1){')
        assert '.70*ease' in js
    else:
        js=js.replace('restore=ease(85,187,u)','restore=.30+.70*ease(85,187,u)')
        assert 'restore=.30' in js
    (d/'scene.js').write_text(js,'utf8')
    driver=(s/'render.cjs').read_text('utf-8-sig')
    driver=driver[:driver.index('const frames=')]+f'const frames=Array.from({{length:{end-start}}},(_,n)=>n+{start});\n'+driver[driver.index('for(const n of frames)'):]
    (d/'render.cjs').write_text(driver,'utf8')
(here/'inset').mkdir(exist_ok=True)
