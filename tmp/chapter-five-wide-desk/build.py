from pathlib import Path
from html import escape
from math import radians, tan

work = Path(__file__).resolve().parent
prior = work.parent / 'chapter-five-desk-split'
rig = (prior / 'delivery/scene.html').read_text('utf8')
template = Path('剪辑/场景模板/绿板桌面/desk.html').read_text('utf8')
end = template.index('</script>', template.index('root.PortalPaperRender={frame:')) + len('</script>')
clean = template[:end] + '</body></html>'

def replace_once(source, old, new):
    assert source.count(old) == 1, old
    return source.replace(old, new)

for old, new in (
        ('surfaceCanvas.width=960', 'surfaceCanvas.width=1920'),
        ('gl_FragCoord.xy/vec2(960.,1080.)', 'gl_FragCoord.xy/vec2(1920.,1080.)'),
        ('out.width=960', 'out.width=1920'),
        ('Wout=960', 'Wout=1920'),
        (' eye=[4.94,-8.32,7.40],target=[4.75,.53,.65];',' initialEye=[4.94,-8.32,7.40],initialTarget=[4.75,.53,.65];let eye,target,f,right,up;'),
        ('const f=unit(sub(world(target),world(eye))), right=unit([f[1],-f[0],0]);','function pose(e,g){eye=e;target=g;f=unit(sub(world(target),world(eye)));right=unit([f[1],-f[0],0]);'),
        ('const up=[right[1]*f[2],-right[0]*f[2],right[0]*f[1]-right[1]*f[0]],focal=', 'up=[right[1]*f[2],-right[0]*f[2],right[0]*f[1]-right[1]*f[0]];} const focal='),
        ('return k=>{\n    const motionTime', 'window.deskWorld=world;return (k,e=initialEye,g=initialTarget)=>{pose(e,g);\n    const motionTime'),
        ("return out.toDataURL('image/jpeg',.975).split(',')[1];", 'return out;')):
    rig = replace_once(rig, old, new)

# Match the reference lens for the real desk, the view through each mouth,
# the projected rim and its desk shadow.
rig = replace_once(rig, 'target:world(g),fov:39', 'target:world(g),fov:37')
assert rig.count('2.8239129') == 3
rig = rig.replace('2.8239129', format(1/tan(radians(37/2)), '.12f'))

film = (work / 'shot.js').read_text('utf8')
extra = '<iframe hidden id="cleanDesk" srcdoc="' + escape(clean, quote=True) + '"></iframe>'
(work / 'scene.html').write_text(replace_once(rig, '</body></html>', extra + '<script>' + film + '</script></body></html>'), 'utf8')
