from pathlib import Path
import json
R=Path(__file__).resolve().parents[1];O=R/'rebuild-11';paths=set()
for name in ['offline-solid','offline-dust']:
 for p in (R/name).rglob('*'):
  if not p.is_file():continue
  if p.suffix in ['.json','.csv'] or (p.suffix=='.txt' and any(w in p.name.lower() for w in ['report','octants','angular','read-me','readme'])):paths.add(p)
for name in ['examples/elastic-results','examples/extended-results']:
 for p in (R/name).glob('*.metadata.json'):paths.add(p)
for p in R.rglob('*'):
 if p.is_file() and p.suffix.lower() in ['.mp4','.webm','.avi','.mov'] and not p.is_relative_to(O):paths.add(p)
rows=json.loads((O/'deleted-files.json').read_text(encoding='utf8'))
for p in sorted(paths):
 p=p.resolve();assert p.is_relative_to(R.resolve()) and not p.is_relative_to(O.resolve())
 rows.append(dict(path=str(p),bytes=p.stat().st_size));p.unlink()
(O/'deleted-files.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
for name in ['offline-solid','offline-dust','examples/elastic-results','examples/extended-results','视频输出']:
 (R/name/'旧结果已删除.txt').write_text('旧模拟结果与视频已按要求永久删除。十一组场景定义、剪辑重建资料及新度规低分辨率结果统一见 D:\\传送门\\rebuild-11。这里保留的旧求解/渲染源码不代表已经迁移到新度规；新计算使用 rebuild-11 内的求解器。\n',encoding='utf8')
print(json.dumps(dict(deleted_files=len(rows),freed_GiB=sum(x['bytes'] for x in rows)/2**30)))
