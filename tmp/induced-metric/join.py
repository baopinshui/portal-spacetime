from pathlib import Path
d=Path('tmp/induced-metric');(d/'scene.js').write_text((d/'camera.js').read_text(encoding='utf-8-sig')+(d/'motion.js').read_text(encoding='utf-8-sig'),encoding='utf8')
