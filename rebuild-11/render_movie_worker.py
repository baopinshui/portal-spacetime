from pathlib import Path
import sys,json,time,subprocess
R=Path(__file__).resolve().parents[1];D=R/'视频输出/新度规高精度'
shots=[s for s in json.loads((D/'manifest.json').read_text(encoding='utf8'))['shots'] if s['group']=='110'][::2]
for s in shots:
    p=D/(s['id']+'_preview.render.json')
    while not p.exists():time.sleep(5)
    audit=json.loads(p.read_text())['statusAudit']
    assert len(audit)==4 and all(set(a['counts'])=={'0'} for a in audit)
    subprocess.run([sys.executable,R/'rebuild-11/movie_batch.py','render',s['id']],check=True)
