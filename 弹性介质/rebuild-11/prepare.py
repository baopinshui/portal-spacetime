from pathlib import Path
import json, shutil, math
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'rebuild-11'
ids=['rel_center','soft_center','hard_center','rel_roll','si_soft_roll','si_hard_roll','rel_flip_edge_far','dust_rel_flip','dust_si_flip','dust_rel_roll','dust_si_roll']
records=[]
for name in ids:
    base=ROOT/'examples'/('elastic-results' if name in ids[:3] else 'extended-results')
    meta=json.loads((base/(name+'.metadata.json')).read_text(encoding='utf-8-sig'))
    src=Path(meta['source'])
    if not src.is_absolute():src=ROOT/src
    assert src.is_file(),src
    config=src.parent/'config.json'
    r=dict(id=name,old_source=str(src),configuration=json.loads(config.read_text(encoding='utf-8-sig')) if config.exists() else None,
           scene=json.loads((base/(name+'.scene.json')).read_text(encoding='utf-8-sig')),
           definition={k:v for k,v in meta.items() if k in ['material','geometry','method','units','physics','source']})
    records.append(r)
(OUT/'eleven-scenes.json').write_text(json.dumps(dict(metric='common-motion-flat',a=.3,h=2*.3/math.pi,scenes=records),ensure_ascii=False,indent=2),encoding='utf8')
# Retain shot/camera/edit instructions, not captured images or numerical states.
for folder in ['视频输出','examples/elastic-results','examples/extended-results']:
    for p in (ROOT/folder).rglob('*.json'):
        if folder.startswith('examples') and not (p.name.endswith('.scene.json') or p.name.endswith('.scenes.json')):continue
        dest=OUT/'recipes'/p.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
for p in (ROOT/'视频输出').rglob('*.txt'):
    dest=OUT/'recipes'/p.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
(OUT/'README.txt').write_text('十一组场景重建记录\n\neleven-scenes.json 保存十一组场景、原始配置和相机场景。新度规固定 a=0.3，h=0.6/pi。\nrecipes 保存原视频镜头、剪辑顺序、相机和导出设置；原求解器与 elastic-view 导出/剪辑源码保留。\n原成片为 1920×1080、60 fps；滚转与翻转十一段共110秒，具体时刻/分屏/镜头见 manifest.json 和场景文件。中心扫过三组另见对应 recipes。\n旧数据与成片已授权永久删除；这里不保存轨迹、渲染图像或视频备份。\n新低分辨率结果放在 results；预览只表示计算形状，不冒充光线追踪成片。\n',encoding='utf8')
targets=set()
for root in ['offline-solid','offline-dust']:
    base=ROOT/root
    for p in base.rglob('*'):
        if not p.is_file():continue
        if 'results' in p.relative_to(base).parts or p.suffix.lower() in ['.h5','.npz','.npy','.png','.jpg','.mp4','.webm','.log'] or (p.suffix=='.html' and 'template' not in p.name):targets.add(p)
        if root=='offline-dust' and 'precision' in p.parts and p.suffix=='.json':targets.add(p)
for root in ['视频输出','elastic-view','examples/elastic-results','examples/extended-results']:
    for p in (ROOT/root).rglob('*'):
        if not p.is_file():continue
        if p.suffix.lower() in ['.gz','.bin','.npy','.npz','.h5','.png','.jpg','.jpeg','.mp4','.webm','.log'] or (root=='视频输出' and p.suffix=='.json'):targets.add(p)
        if root=='elastic-view' and p.name=='frames.json':targets.add(p)
# Every destructive target is resolved and checked to remain in the workspace.
manifest=[]
for p in sorted(targets):
    resolved=p.resolve();assert resolved.is_relative_to(ROOT.resolve()) and resolved!=ROOT.resolve()
    manifest.append(dict(path=str(resolved),bytes=p.stat().st_size))
(OUT/'deleted-files.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
for row in manifest:Path(row['path']).unlink()
print(json.dumps(dict(scenes=len(records),deleted_files=len(manifest),freed_GiB=sum(x['bytes'] for x in manifest)/2**30)))
