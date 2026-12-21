from pathlib import Path
from collections import Counter
import json,re,sys
w=Path(__file__).resolve().parent
root=w.parents[1]
sys.path.insert(0,str(root/'elastic-view'))
from chapter_film_color import film_shader
def tc(n):
    return f'{n//216000:02}:{n//3600%60:02}:{n//60%60:02}:{n%60:02}'
def norm(s):return re.sub(r'\s+','',s)
definition=re.compile(r'vec3\s+displayCurve\s*\(vec3 x\)\s*\{([^}]+)\}')
ref=norm(definition.search((root/'portal_realtime_v3_3.html').read_text('utf8'))[1])
# Only files feeding the checked sequence version; annotations render in their own layer.
def resolve(path):
    return root/'tmp'/('chapter-seven-'+path)
def shaders(paths):
    found=[]
    for p in paths.split():
        matches=list((root/'tmp').glob('chapter-seven-'+p))
        assert matches,p
        found+=sorted(matches)
    return found
def inspect(p):
    s=p.read_text('utf-8-sig')
    if p.suffix=='.html':
        # Inspect each physical beauty shader separately, excluding compute/hit-only scripts.
        progs=[v for v in re.findall(r'<script\b[^>]*>([\s\S]*?)</script>',s) if 'vec3 displayCurve(' in v and 'void main()' in v]
        assert progs,p
        for prog in progs:
            assert norm(definition.search(prog)[1])==ref,p
            assert re.search(r'outColor\s*=\s*[^;]*displayCurve\(displayRGB\)[^;]*;',prog),p
        return '有曲线'
    out=re.findall(r'outColor\s*=\s*([^;]+);',s)[-1]
    assert 'displayCurve' not in s and (norm(out)=='vec4(pow(clamp(col,0.,1.),vec3(1./2.2)),1.)' or ('fieldLight+fieldTrans*display' in out and 'display=pow(clamp(col,0.,1.),vec3(1./2.2))' in norm(s))),p
    return '缺曲线'
spec={}
def add(starts,sources,assembly,where):
    for a in starts:spec[a]=(sources,assembly,where)
add([108113],'manual-cue/shot.html','manual-cue/manual.py','俯冲场景')
add([108197],'editor70/shot.html','editor70/encode.py','俯冲与升格场景')
add([108264,108367],'pyramid-debris/shot.html','editor70/encode.py','断面标题与回望场景')
add([108571],'half-orbit/shot.html','half-orbit/encode.py','回撤和环绕')
add([108927],'dust-right/lattice.html','dust-right/encode.py','尘埃点阵')
add([109404],'dust-right/speed.html dust-right/rise.html','dust-right/encode.py','尘埃推导背景')
add([110695],'dust-right/flight.html dust-right/trim.html dust-right/mid.html dust-right/near.html','dust-even/encode_even.py','翻转尘埃')
add([111141],'dust-right/flight.html dust-roll/bridge.html dust-roll/roll.html','dust-even/encode_even.py','倒带和桥接')
add([111217],'dust-even/roll.html','dust-even/encode_even.py','滚转尘埃')
add([111915,112166,112379],'','plane-impact/draw.py','桌面二维解析演示')
add([112657,112948],'','stress-words/render.py','桌面弹性体和词头飞字')
add([113147],'center-pull/capture/solid.frag','center-pull/prepare.py','顶面拉远的三维场景；开头承接纸面贴图')
add([113265],'center-pull/五秒从全景起/capture/solid.frag','center-pull/五秒从全景起/install.jsx','双门全景')
add([113562,113598],'exit-five/view_exit/solid.frag exit-five/tail_entry/solid.frag center-split/view_entry/solid.frag center-split/outgoing/solid.frag','exit-five/assemble.py','双机位和上推画面')
add([114153,114297,114337],'si-quad/*/solid.frag','si-quad/compose.py','软硬介质的各机位')
add([114931],'corner/*/solid.frag rigid-desk/live-outgoing/solid.frag','rigid-desk/assemble.py','偏心翻转及出射旋转')
add([116056],'rigid-desk/live-outgoing/solid.frag','rigid-desk/assemble.py','仅退出的模拟层；最后有像素的帧 00:32:14:56，其后为纯书桌')
add([116255,116507,116719],'','rigid-desk/render.cjs','书桌三维演示')
add([116971],'roll-three/*/solid.frag','roll-three/compose.py','上推的三个算例；00:32:29:33 起有模拟像素，00:32:30:13 起占满画面，退出的书桌不适用')
add([117438],'flip-limit/capture/solid.frag roll-limit/rel_roll/solid.frag roll-limit/si_hard_roll/solid.frag','flip-limit/build.py','三屏到全屏，中央和两侧模拟画面')
add([117729],'flip-limit/capture/solid.frag','flip-limit/build.py','曲率/压强图的底层三维场景；体渲染与推导压暗单独合成')
add([118020,118337,118654],'voxel-exit/capture/solid.frag flip-limit/capture/solid.frag','voxel-exit/publish.py','穿门和碎裂系列的三维底图；独立公式/色标层不计')
add([119105,119432,120155],'thin-pair/hard/solid.frag thin-pair/soft/solid.frag','thin-pair/compose.py','相应可见的硬/软材料模拟机位')
add([120455],'tidal-paper/hard/solid.frag tidal-paper/soft/solid.frag','tidal-paper/build.py','仅退出的算例层；最后有像素的帧 00:33:28:38，其后为纯桌面')
add([120681,120933],'','tidal-paper/build.py','纸面速度箭头与推导')
add([121289],'','aerogel/shot.js','书桌气凝胶')
rows=json.loads((w/'active-clips.json').read_text('utf-8-sig'))
media=[r for r in rows if 108113<=r[1]<121682 and r[4].endswith('.mp4') and not any(r[6:8])]
report=['第七节显示曲线逐镜核查','当前 Premiere 主序列「传送门」，60 fps。时间区间含入点、不含出点。只统计实际被引用的画面素材，透明参数和字幕不计。','判断来自生成用着色器颜色输出和合成程序。数值色图、纸面绘图、书桌材质及推导压暗按各自设计处理。','']
counts=Counter()
fix=w.parent/'chapter-seven-display-fix'
delivery={(v,a,b,Path(dst)) for v,a,b,ip,src,dst,frames in json.loads((fix/'manifest.json').read_text('utf8'))}
for v,a,b,ip,path,*others in sorted(media,key=lambda x:(x[1],x[0])):
    sources,assembly,place=spec[a] if a!=111663 else (('dust-overview/back.html','dust-overview/encode_media.py','回放背后的滚转场景') if v==0 else ('dust-overview/capture/solid.frag','dust-overview/encode_media.py','仅回放小窗。序列不透明度大于零的首末帧 00:31:01:04 和 00:31:09:24'))
    assert resolve(assembly).is_file() and Path(path).is_file()
    paths=shaders(sources) if sources else []
    states={inspect(p) for p in paths}
    assert len(states)<=1,(a,states)
    status=next(iter(states),'独立画风')
    if (v,a,b,Path(path)) in delivery:
        assert status=='缺曲线'
        for p in paths:
            applied=film_shader(p.read_text('utf8'),p.parent)
            assert 'displayCurve(displayRGB)' in applied and norm(definition.search(applied)[1])==ref
        status='已修正'
    counts[status]+=1
    report += [f'{tc(a)} — {tc(b)}  V{v+1}  {status}  {Path(path).name}', '  '+place,'  合成/来源  '+str(resolve(assembly).relative_to(root))]
    if paths:report+=['  着色器  '+'；'.join(str(p.relative_to(root)) for p in paths)]
    if status=='已修正':report+=['  修正素材  '+path,'  显示曲线  elastic-view/chapter_film_color.py；tmp/chapter-seven-display-fix/correct.py']
    report+=['']
assert set(spec)|{111663}=={row[1] for row in media}
report.insert(3,'画面素材共 '+str(len(media))+' 段。'+'，'.join(f'{k} {v} 段' for k,v in counts.items())+'。同一时段的不同视频轨分别计数。')
(w/'第七节显示曲线逐镜核查.txt').write_text('\n'.join(report),'utf-8-sig')
print(counts,len(media))
