"""Post-solver export hook. Called only after the independent worker completes."""
from pathlib import Path
import importlib.util, json

def finish(source,preview):
    here=Path(__file__).resolve().parent
    target=here.parent/'examples'/'material-results'/'slow-rim-exterior'
    spec=importlib.util.spec_from_file_location('portal_material_export',here/'export.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    report=module.export(source,target,stride=6)
    result=dict(viewer=str(here.parent/'portal_realtime_v3_3.html'),scene=str(target/'scene.json'),folder=str(target),
                bytes=report['bytes'],start=report['start'],end=report['end'],packets=len(report['packets']),termination=report['termination'])
    (target/'display-summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    return result
