from pathlib import Path
d=Path('tmp/static-observers');s=Path('tmp/induced-metric/camera.js').read_text(encoding='utf-8-sig');(d/'scene.js').write_text(s+(d/'motion.js').read_text(encoding='utf-8-sig'),encoding='utf8')
