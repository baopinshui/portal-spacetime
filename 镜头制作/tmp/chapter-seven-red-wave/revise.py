"""Encode the two revised shots and prepare the in-place Premiere media relink."""
from production import encode, json, os, pair, probe, root, rows, w


def prepare(particles=False):
    manifest = []
    suffix = '_修订_粒子' if particles else '_修订'
    key = 'particles' if particles else 'correction'
    for start, end, original, _, channel in (rows[2:] if particles else rows[1:]):
        name = original.removesuffix('.mp4') + suffix + '.mp4'
        dest = root/'剪辑/视频'/name
        temp = w/name
        if dest.exists():
            raise FileExistsError(dest)
        encode(start, end, temp)
        os.link(temp, dest)
        manifest.append([start, end, name, '', channel])
    (w/f'{key}.json').write_text(json.dumps(manifest, ensure_ascii=False), 'utf8')
    jsx = (pair/'relink.jsx').read_text('utf-8-sig')
    jsx = jsx.replace(pair.name, w.name).replace('edits.json', f'{key}.json')
    jsx = jsx.replace('_原版材质', '_粒子' if particles else '_修订').replace('原版材质', '断面粒子' if particles else '凝胶砂岩修订')
    (w/f'relink-{key}.jsx').write_text(jsx, 'utf-8-sig')
    preview = (w/'preview.jsx').read_text('utf-8-sig')
    (w/f'preview-{key}.jsx').write_text(preview.replace('premiere-review.mp4',review_name(particles)), 'utf-8-sig')


def review_name(particles):
    return 'premiere-particles-review.mp4' if particles else 'premiere-deformed-review.mp4'


def publish(particles=False):
    source = w/review_name(particles)
    probe(source, rows[-1][1]-rows[0][0])
    for dest in [root/'视频输出/凝胶与红砂岩_剖面与碎裂.mp4', w/'premiere-review.mp4']:
        staging = dest.with_suffix('.publishing.mp4')
        os.link(source, staging)
        os.replace(staging, dest)


if __name__ == '__main__':
    import sys
    if '--publish' in sys.argv:
        publish('--particles' in sys.argv)
    else:
        prepare('--particles' in sys.argv)
