import json
from pathlib import Path
p=Path(__file__).resolve().parent
data=json.loads((p/'timeline.json').read_text(encoding='utf-8-sig'))
clips=[c for c in data['list'] if c['v']==0]
if __name__=='__main__':
 for i,c in enumerate(clips):
  print(i,c['a'],c['b'],c['ip'],c['name'])
