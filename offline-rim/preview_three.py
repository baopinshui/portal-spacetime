"""Write one standalone gel viewer with a direction selector."""
import json
import sys
from pathlib import Path

EXPORTER=Path(__file__).resolve().parent/'experiments'/'slow-wave'
sys.path.append(str(EXPORTER))
from export_preview import preview_data

NAME='弹道凝胶三方向预览.html'

def export_three(root,cases):
    datasets=[]
    for mode,label in cases:
        data,complete=preview_data(root/mode/'gel'/'simulation.h5')
        if not complete:raise ValueError(f'Case still incomplete: {mode}')
        data['label']=label
        datasets.append(data)
    template=(EXPORTER/'preview-template.html').read_text(encoding='utf8')
    options=''.join(f'<option value="{i}">{label}</option>' for i,(_,label) in enumerate(cases))
    selector=f'<label>入射方向 <select id="direction">{options}</select></label>'
    template=template.replace('__TITLE__','弹道凝胶三方向预览').replace('__HEADING__','弹道凝胶撞框')
    template=template.replace('__SELECTOR__',selector).replace('__VIEWER_LINK__','')
    payload=json.dumps(datasets,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    script="""const cases=__CASES__;
const direction=document.getElementById('direction');
const selected=Number(location.hash.slice(1));
direction.selectedIndex=Number.isInteger(selected)&&selected>=0&&selected<cases.length?selected:0;
direction.onchange=()=>{location.hash=direction.value};
window.addEventListener('hashchange',()=>location.reload());
const DATA=cases[direction.selectedIndex];"""
    html=template.replace('const DATA=__DATA__;',script.replace('__CASES__',payload))
    destination=root/NAME
    temp=destination.with_suffix('.tmp')
    temp.write_text(html,encoding='utf8')
    temp.replace(destination)
    return str(destination)

def export_direction(folder,label,*,paused=False,source_path=None):
    if paused and (folder/'run.lock').exists():
        raise RuntimeError('Wait for the solver to close the checkpoint')
    data,complete=preview_data(folder/'simulation.h5')
    if not complete and not paused:
        raise ValueError('Cannot preview an unfinished trajectory')
    data['label']=label
    if source_path is not None:data['source']=str(source_path)
    material='钢铁' if data['material'].get('kind')==1 else '弹道凝胶'
    title=f'{material} · {label}'
    template=(EXPORTER/'preview-template.html').read_text(encoding='utf8')
    template=template.replace('初速 3 m/s',f"初速 {data['body']['speed']:g} m/s")
    template=template.replace('__SELECTOR__','').replace('__VIEWER_LINK__','').replace('__TITLE__',title).replace('__HEADING__',title)
    payload=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    suffix=f"暂停预览-{data['times'][-1]:.6f}s" if paused else "预览"
    destination=folder.parent/f'{label}{suffix}.html'
    temp=destination.with_suffix('.tmp')
    temp.write_text(template.replace('__DATA__',payload),encoding='utf8')
    temp.replace(destination)
    return destination
