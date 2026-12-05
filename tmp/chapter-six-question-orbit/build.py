from pathlib import Path
import json
import re
import os

import cv2
import numpy as np
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from PIL import Image, ImageDraw, ImageFont

w = Path(__file__).resolve().parent
root = w.parents[1]
start, full, end = 90840, 91170, 91778
cuts = [[start, full, '第六节_问号透出传送门.mp4'], [full, end, '第六节_半空绕行至静止B门.mp4']]
checks = [-1, 0, 33, 77, 123, 164, 192, 220, 266, 329, 330, 428, 579, 716, 823, 937]

def prepare():
    shot = (w / 'orbit.js').read_text('utf8')
    saved = json.loads((w.parent / 'chapter-six-intuition/delivery/scene.json').read_text('utf8'))
    scene = {key:saved[key] for key in ('params','mouths','objects')}
    source = (root / 'portal_realtime_v3_3.html').read_text('utf-8-sig')
    marker = 'syncParameters();syncCameraUI();initialize();'
    assert source.count(marker) == 1
    filename = Path(os.environ['WINDIR']) / 'Fonts/arialbd.ttf'
    face = TTFont(filename)
    glyphs = face.getGlyphSet()
    glyph = face.getBestCmap()[ord('?')]
    bounds = face['glyf'][glyph]
    em = 438
    size = em / face['head'].unitsPerEm
    cx, cy = (bounds.xMax+bounds.xMin)/2, (bounds.yMin+bounds.yMax)/2
    path = SVGPathPen(glyphs)
    glyphs[glyph].draw(TransformPen(path,(size,0,0,-size,-size*cx,size*cy)))
    # Find an interior point in the upper hook. Zooming into this inked area lets
    # all four corners pass through the graphic without a dissolve at the end.
    font = ImageFont.truetype(str(filename),em)
    l,t,r,b = font.getbbox('?')
    im = Image.new('L',(r-l,b-t))
    ImageDraw.Draw(im).text((-l,-t),'?',font=font,fill=255)
    pixels = np.asarray(im)
    cols = np.nonzero(pixels.max(axis=0))[0]
    pixels = pixels[:,cols[0]:cols[-1]+1]
    distance = cv2.distanceTransform(np.pad((pixels>240).astype('uint8'),1),cv2.DIST_L2,5)[1:-1,1:-1]
    h,ww = distance.shape
    upper = distance[:h//2,ww//2:]
    y,x = np.unravel_index(np.argmax(upper),upper.shape)
    focus = [float(x+ww//2-(ww-1)/2), float(y-(h-1)/2)]
    config = dict(path=path.getCommands(), focus=focus, scene=scene)
    shot = shot.replace('/* CONFIG */',json.dumps(config,ensure_ascii=False))
    (w/'scene.html').write_text(source.replace(marker,'(()=>{'+shot+'})();\n'+marker),'utf8')
    previous = w.parent/'chapter-six-b-reveal/render.cjs'
    driver = previous.read_text('utf8').replace("mode==='probe'?'probe.html':'scene.html'","'scene.html'")
    driver = driver.replace('beginFollow(', 'beginOrbit(').replace('transitFrame(', 'orbitFrame(').replace('range(511,1024)',f'range(0,{end-start})')
    (w/'render.cjs').write_text(driver,'utf8')
    template = w.parent/'chapter-six-reference-clock'
    script = (template/'install.jsx').read_text('utf-8-sig').replace(template.name,w.name)
    script = script.replace('第六节_翻转后圆盘钟读数.mp4','第六节_方块与门心的相对速度.mp4').replace('a===89434&&b===89647','a===90484&&b===90840').replace('a<90311&&b>89647','a<91778&&b>90840')
    script = re.sub(r'var edits=\[.*?\];','var edits='+json.dumps(cuts,ensure_ascii=False)+';',script)
    (w/'install.jsx').write_text(script,'utf-8-sig')
    script = (template/'proof.jsx').read_text('utf-8-sig').replace(template.name,w.name)
    script = re.sub(r'var frames=\[.*?\]','var frames='+str([start+k for k in checks]),script)
    (w/'proof.jsx').write_text(script,'utf-8-sig')
    (w/'program').mkdir(exist_ok=True)

if __name__=='__main__':
    prepare()
