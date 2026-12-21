from pathlib import Path
from time import sleep

import numpy as np
from PIL import Image, ImageDraw

d = Path(__file__).parent
sheet = Image.new('RGB', (1200, 496))
labels = ImageDraw.Draw(sheet)
for i, frame in enumerate([189, 263, 450, 1012, 1072, 1172]):
    for attempt in range(100):
        try:
            pr = Image.open(d / f'pr{i}.png').convert('RGB')
            break
        except OSError:
            if attempt == 99:
                raise
            sleep(.25)
    pr = pr.resize((400, 225))
    ref = Image.open(d / 'delivery' / f'f{frame:04d}.jpg').convert('RGB').resize(pr.size)
    error = np.abs(np.asarray(pr, dtype=float)[:183] - np.asarray(ref, dtype=float)[:183]).mean()
    print(frame, round(error, 3))
    assert error < 5, (frame, error)
    x, y = i % 3 * 400, i // 3 * 248
    sheet.paste(pr, (x, y))
    n = 56097 + frame
    labels.text((x + 5, y + 229), f'{n//3600:02d}:{n//60%60:02d}:{n%60:02d}', fill='white')
sheet.save(d / 'PR换场与共速核对.jpg', quality=94)
