"""Read the installed client's two block assets directly into the renderer."""
import base64
import json
import os
import sys
from pathlib import Path
from zipfile import ZipFile

version = '1.20.1'
jar = Path(os.environ['APPDATA']) / '.minecraft/versions' / version / (version + '.jar')
with ZipFile(jar) as client:
    def model(name):
        return json.loads(client.read(f'assets/minecraft/models/block/{name}.json'))

    def texture(name):
        source = client.read(f'assets/minecraft/textures/{name}.png')
        return 'data:image/png;base64,' + base64.b64encode(source).decode()

    slime, glass = model('slime_block'), model('glass')
    inner, outer = slime['elements']
    assert outer['from'] == [0] * 3 and outer['to'] == [16] * 3
    assert all(v['uv'] == [*inner['from'][:2], *inner['to'][:2]] for v in inner['faces'].values())
    assert glass['parent'].split(':')[-1] == 'block/cube_all'
    maps=dict(slime=texture(slime['textures']['texture']),
                          glass=texture(glass['textures']['all'].split(':')[-1]),
                          innerMin=[x/16 for x in inner['from']], innerMax=[x/16 for x in inner['to']])
    if '--sandstone' in sys.argv:
        rock=model('red_sandstone')
        for face, path in rock['textures'].items():
            maps['rock'+face.title()]=texture(path.split(':')[-1])
    print(json.dumps(maps))
