import csv
import hashlib
import io
import json
import os
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

w=Path(__file__).resolve().parent
root=w.parents[1]
temp=Path(os.environ['TEMP'])
archive=root/'备份/剪辑重渲染源文件_截至25分49秒21帧.zip'
source=set('.py .pyw .ps1 .cmd .bat .js .cjs .jsx .mjs .ts .tsx .html .htm .css .glsl .frag .vert .comp .wgsl .cpp .cc .h .hpp .cu .ipynb .tex .svg .blend .aep .c .rs .toml .yml .yaml .json .jsonl .md .txt .csv .srt .tsv .ffconcat .xml .sce .maple .nb .sty .m'.split())
image=set('.jpg .jpeg .png .webp .tif .tiff .pdf .gif .otf .ttf .woff .woff2'.split())
data=set('.h5 .hdf5 .npy .npz .bin .dat .pt .vdb'.split())
ext_inputs=root/'剪辑/视频/andrewglez'
exclude={'node_modules','__pycache__','.git','.venv','venv','site-packages','user data','default','gpuCache'.lower(),'system profile',
         'shadercache','grshadercache','dawncache','component_crx_cache','local storage','code cache','clones','adobe premiere pro auto-save',
         'crashpad','network','optimizationguidepredictionmodels','cacheddata','extensions','.pytest_cache'}
project_dirs=['tmp','剪辑/分镜','剪辑/场景模板','剪辑/视频','proper-portal','studio','embedding','dynamic-lab','elastic-view','material-view',
              'offline-rim','offline-thin','offline-solid','offline-steel','offline-dust','rebuild-11','视频输出','examples']
temp_names=('portal-ch6-','portal-six-','portal_','portal-intro-','portal-title-','portal-shot-','gr_manim_','paperfilm-review')
def walk(d):
    for here,subs,files in os.walk(d):
        # A few Chromium profiles have arbitrary directory names. Omit the whole profile.
        if 'Local State' in files or 'DevToolsActivePort' in files:
            subs.clear()
            continue
        subs[:]=[s for s in subs if s.lower() not in exclude and not s.lower().startswith(('chrome-','chrome_','chromium-','edge-'))]
        for name in files:
            yield Path(here)/name

rows=json.loads((temp/'portal_edit_inventory_1206.json').read_text('utf-8-sig'))['value']['#value'].splitlines()
timeline=[r.split('\t') for r in rows]
files={}
outside=[]
def add_file(p,area,base,media_inputs=False):
    ext=p.suffix.lower()
    inext=p.is_relative_to(ext_inputs)
    if p.name.startswith('~$') or ext not in source|data|{'.prproj','.srt','.docx'} and not (inext or media_inputs and ext in image):
        return
    if not p.is_file():return
    pure=p.relative_to(base)
    if ext in data:
        if (pure.parts[0] in {'tmp','剪辑'} or area=='系统临时目录') and p.stat().st_size<=2*1024**2 and ext in {'.npy','.npz'}:
            files[area+'/'+pure.as_posix()]=p
        else:
            outside.append((area,str(pure),p.stat().st_size))
    if not (ext in source or (ext in image and media_inputs) or inext or
            (p.parent==root/'剪辑' and ext in {'.prproj','.srt'}) or
            (p.parent==root and p.name in {'讲稿.docx','讲稿_一行一屏.docx'})):
        return
    files[area+'/'+pure.as_posix()]=p

for p in root.iterdir():
    if p.is_file():add_file(p,'项目',root)
for p in (root/'剪辑').iterdir():
    if p.is_file():add_file(p,'项目',root)
for dn in project_dirs:
    for p in walk(root/dn):
        input_image=dn in {'剪辑/视频','剪辑/场景模板','剪辑/分镜'}
        if dn=='tmp' and p.suffix.lower() in image:
            parts=p.relative_to(root/'tmp').parts
            input_image=(p.suffix.lower() in {'.pdf','.ttf','.otf','.woff','.woff2'}
                         or bool({'math','art','sprites','assets','textures','formula','labels','glyphs','figures'} & {s.lower() for s in parts[:-1]})
                         or (len(parts)<=2 and not re.match(r'^(pr-|f\d+\.|frame[-_]?\d|proof|scout|contact|preview)',p.name,re.I)))
        add_file(p,'项目',root,input_image)
for d in temp.iterdir():
    if d.is_dir() and d.name.startswith(temp_names):
        for p in walk(d):
            add_file(p,'系统临时目录',temp)
    elif d.is_file() and d.name.startswith(('portal-','portal_')) and d.suffix in {'.py','.cjs','.js','.jsx','.mjs','.ps1'}:
        add_file(d,'系统临时目录',temp)

print(len(files),'files;',round(sum(p.stat().st_size for p in files.values())/2**20,1),'MiB original data;',len(outside),'separate numerical files',flush=True)
if '--list' in sys.argv:
    print([(n,round(p.stat().st_size/2**20,1)) for n,p in sorted(files.items(),key=lambda it:it[1].stat().st_size,reverse=True)[:12]])
    sys.exit()

def tab(rows):
    s=io.StringIO()
    csv.writer(s,delimiter='\t',lineterminator='\n').writerows(rows)
    return s.getvalue().encode('utf-8-sig')

if archive.exists():
    raise FileExistsError(archive)
partial=archive.with_suffix('.part')
if partial.exists():
    raise FileExistsError(partial)
with zipfile.ZipFile(partial,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=2,allowZip64=True) as z:
    digests=[]
    for name,p in sorted(files.items()):
        v=p.read_bytes()
        z.writestr(name,v)
        digests.append((hashlib.sha256(v).hexdigest(),len(v),name))
    z.writestr('索引/文件校验_SHA256.tsv',tab([('SHA256','字节','归档路径'),*digests]))
    z.writestr('索引/PR画面时间线_60fps.tsv',tab([('视频轨_从0计','起帧','止帧_不含','素材入帧','素材出帧','剪辑名','当前媒体路径'),*timeline]))
    z.writestr('索引/另存的数值数据路径.tsv',tab([('位置','相对路径','字节'),*outside]))
    z.writestr('恢复说明.txt',('本快照对应《传送门》60 fps Premiere 主序列，画面剪至 00:25:49:21。\n'
        '项目/ 对应 D:/传送门/，系统临时目录/ 对应本机 %TEMP%/。索引内逐条记录了已剪的时间线画面和源文件校验值。\n'
        '保留找到的制作脚本、HTML 渲染器、场景、轨迹、分镜及指定静态素材。andrewglez 原始测地线视频位于 项目/剪辑/视频/andrewglez/geodesic.mov。\n'
        '大部分成片、缓存帧、离线物理场数据和软件环境不在包中。部分画面依赖上一版片段或从 PR 导出的前一镜帧，需按依赖顺序重建。另存的数值数据为扫描到的文件路径清单，未逐项确认是否为时间线所需。\n'
        '本包是原始制作材料的快照；全片从空目录重建的覆盖率及总耗时尚未验证。源码含按当时本机目录编写的路径。优先解到隔离目录做测试。\n'
        '最近的分屏镜头使用 项目/tmp/chapter-six-b-fork/scene.html 和同目录 render.cjs。核对帧命令为 node render.cjs sample --frames=0,440,658,812,1258，结果写入 sample。\n').encode('utf-8-sig'))
with zipfile.ZipFile(partial) as z:
    assert z.testzip() is None
    records=csv.reader(io.StringIO(z.read('索引/文件校验_SHA256.tsv').decode('utf-8-sig')),delimiter='\t')
    next(records)
    for dig,size,name in records:
        v=z.read(name)
        assert len(v)==int(size) and hashlib.sha256(v).hexdigest()==dig,name
partial.rename(archive)
print(archive,round(archive.stat().st_size/2**20,1),'MiB verified',flush=True)
