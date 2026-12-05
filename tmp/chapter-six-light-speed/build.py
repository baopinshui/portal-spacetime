import json
import re
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator, CubicHermiteSpline

w = Path(__file__).resolve().parent
previous = w.parent / 'chapter-six-multiple'
route = json.loads((previous/'route.json').read_text('utf8'))
config = route['cfg']
config['mouths'][0] = route['steady']
config['params'].update(a=0, h=0)
p = route['frames'][-1]
config['settings'].update(step=.06, budget=1800, fov=p['fov'], doppler=True, colorShift=True, fogDistance=p['fogDistance'])
samples = [1,1.03,1.08,1.16,1.25,1.5,2,3,4,6,10,20,60,1000,299792458]
keys = [0,32,65,105,142,170,188,198,205,223,242,251]
values = np.log([1,1.12,1.45,2.4,4.5,9,18,40,100,13000,39000000,299792458])
slope = PchipInterpolator(keys,values).derivative()(keys)
slope[[0,-1]] = 0
curve = CubicHermiteSpline(keys,values,slope)
speeds = [float(np.exp(curve(k))) if k<keys[-1] else 299792458 for k in range(291)]
assert speeds[0]==1 and np.min(np.diff(speeds))>=0
(w/'speeds.json').write_text(json.dumps(speeds),'utf8')
js = (w/'shot.js').read_text('utf8').replace('FILM_CONFIG',json.dumps(config)).replace('FILM_POSE',json.dumps(p)).replace('PROBE_SPEEDS',json.dumps(samples))
js = js.replace('FILM_SPEEDS',json.dumps(speeds))
s = (previous/'scene.html').read_text('utf8')
i = s.index('(()=>{window.beginWait=')
j = s.index('syncParameters();syncCameraUI();initialize();',i)
s = s[:i] + '(()=>{'+js+'})();\n'+s[j:]
(w/'scene.html').write_text(s,'utf8')
mask = (previous/'setup_mask.py').read_text('utf8')
ns = {}
exec(mask[mask.index('def instrument('):mask.index('src=(w.parent')],ns)
(w/'probe.html').write_text(re.sub(r'<script[^>]*type="x-shader/[^"]+"[^>]*>[\s\S]*?</script>',ns['instrument'],s),'utf8')
runner = (w.parent/'chapter-six-axis-flight/render.cjs').read_text('utf8').replace('range(0,1396)','range(0,291)')
(w/'render.cjs').write_text(runner,'utf8')
