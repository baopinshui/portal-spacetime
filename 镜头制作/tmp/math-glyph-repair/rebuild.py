from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import json
import subprocess as sp
import sys

from PIL import Image

work = Path(__file__).resolve().parent
tmp = work.parent
root = tmp.parent
dest = root / '剪辑/视频/数学角标修订'
dest.mkdir(exist_ok=True)
sys.path.insert(0, str(tmp / 'film-parameter-overlay'))
from make import ff, line_image

inventory = json.loads((tmp / 'side-label-current/live.json').read_text('utf-8-sig'))


def load_module(name, path):
    spec = spec_from_file_location(name, tmp / path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def source(frame, track):
    matches = [Path(row[5]) for row in inventory if row[:2] == [track, frame]]
    assert len(matches) == 1, (frame, track)
    return matches[0]


def media_info(path):
    cmd = [ff.with_name('ffprobe.exe'), '-v', 'error', '-select_streams', 'v:0',
           '-show_entries', 'stream=width,height,avg_frame_rate,nb_frames,pix_fmt,codec_name', '-of', 'json', path]
    return json.loads(sp.check_output(cmd))['streams'][0]


def target(frame, track=1):
    return dest / source(frame, track).name


def alpha(frame, frames, changes, track=1, filters=None):
    path = target(frame, track)
    total = int(media_info(source(frame, track))['nb_frames'])
    vf = list(filters or [])
    if changes < total:
        vf.append(f'tpad=stop_mode=clone:stop={total-changes}')
    vf.append('setsar=1')
    cmd = [ff, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', '1920x1080',
           '-r', '60', '-i', '-', '-an', '-vf', ','.join(vf), '-frames:v', str(total),
           '-c:v', 'qtrle', '-pix_fmt', 'argb', '-threads', '2', path]
    with sp.Popen(cmd, stdin=sp.PIPE) as proc:
        count = 0
        for im in frames:
            proc.stdin.write(im.tobytes())
            count += 1
        proc.stdin.close()
        assert proc.wait() == 0 and count == changes, (path, count, changes)
    print(path.name, total, flush=True)


def translated(old, new, offsets):
    for y in offsets:
        im = Image.new('RGBA', old.size)
        im.paste(old, (0, -y))
        im.paste(new, (0, 1080-y))
        yield im


def rebuild_huds():
    center = load_module('center_labels', 'chapter-seven-center-pull/labels.py')
    full = center.overlay
    full.save(center.here / 'params.png')
    # The original layer fades on after frame 12 and remains opaque from frame 34.
    alpha(113147, [full]*35, 35, filters=['format=rgba', 'fade=t=in:s=12:n=22:alpha=1'])
    alpha(113265, [full], 1)
    pair = full.copy()
    pair.alpha_composite(line_image('相机四速：跟随实际位移', (255,255,255)), (973,197))
    pair.save(tmp / 'chapter-seven-center-split/分屏参数.png')
    offsets = []
    for k in range(36):
        t = k / 36
        offsets.append(2*round(1080*t**3*(10-15*t+6*t*t)/2))
    alpha(113562, translated(full, pair, offsets), 36, track=3)
    alpha(113598, [pair], 1)
    quad = load_module('quad', 'chapter-seven-si-quad/compose.py')
    alpha(114153, quad.reset_hud(), quad.turn)
    hard = quad.hard_hud()
    alpha(114297, quad.slide_hud(hard), quad.push)
    four = quad.labels(100)
    four.alpha_composite(hard, (0,540))
    four.save(quad.w / 'quad-hud.png')
    alpha(114337, [four], 1)
    corner = load_module('corner', 'chapter-seven-corner/assemble.py')
    alpha(114931, corner.hud_frames(), corner.expand)
    desk = load_module('desk', 'chapter-seven-rigid-desk/assemble.py')
    tail = corner.labels(0)
    def outgoing():
        for k in range(42):
            im = Image.new('RGBA', tail.size)
            im.paste(tail, (desk.edge(k)-1920,0))
            yield im
    alpha(116056, outgoing(), 42)
    roll = load_module('roll', 'chapter-seven-roll-three/compose.py')
    alpha(116971, roll.labels(), roll.push)


def rebuild_collision():
    sys.path.insert(0, str(tmp / 'chapter-seven-stress-words'))
    import render as words
    draw = words.previous
    draw.media = dest
    draw.w = work
    first = draw.frame(0)
    for f,track,frames in [(111915,1,(first for _ in range(251))),
                           (112166,0,(draw.frame(k) for k in range(213))),
                           (112379,0,(draw.frame(k) for k in range(213,491))),
                           (112657,0,(words.frame(k) for k in range(291)))]:
        name = source(f, track).stem
        draw.encode(name, frames)
        print(name, flush=True)


def manifest():
    rows = []
    for track,start,end,name,ip,old,disabled in inventory:
        new = dest / Path(old).name
        if new.is_file():
            original, updated = media_info(old), media_info(new)
            assert original == updated, (new, original, updated)
            rows.append([track,start,end,ip,old,str(new),int(updated['nb_frames'])])
    assert len(rows) == 14, len(rows)
    (work/'sources.json').write_text(json.dumps(rows, ensure_ascii=False), 'utf8')


if __name__ == '__main__':
    {'hud':rebuild_huds, 'collision':rebuild_collision, 'manifest':manifest}[sys.argv[1]]()
