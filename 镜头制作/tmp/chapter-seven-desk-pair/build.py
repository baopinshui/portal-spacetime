from pathlib import Path
import json
import os
import subprocess

w = Path(__file__).resolve().parent
root = w.parents[1]
previous = w.parent / 'chapter-seven-aerogel'
start, stop = 121682, 121766
name = '第七节_气凝胶分为黏液块与玻璃_原版材质.mp4'
review = w / 'premiere-review.mp4'
ff = next((Path(os.environ['LOCALAPPDATA']) / 'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))


def check_format(path):
    info = subprocess.check_output([ff.with_name('ffprobe.exe'), '-v', 'error', '-select_streams', 'v:0',
                                    '-show_entries', 'stream=width,height,avg_frame_rate,nb_frames', '-of', 'json', path])
    stream, = json.loads(info)['streams']
    assert (stream['width'], stream['height'], stream['avg_frame_rate'], int(stream['nb_frames'])) == (1920, 1080, '60/1', stop - start)


def prepare():
    assert sorted(p.name for p in (w / 'frames').glob('f*.jpg')) == [f'f{i:04d}.jpg' for i in range(stop - start)]
    editor_media = root / '剪辑/视频' / name
    subprocess.run([ff, '-loglevel', 'error', '-y', '-framerate', '60', '-i', w / 'frames/f%04d.jpg',
                    '-frames:v', str(stop-start), '-an', '-vf',
                    'scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1',
                    '-c:v', 'libx264', '-crf', '14', '-preset', 'fast', '-pix_fmt', 'yuv420p', '-color_range', 'tv',
                    '-colorspace', 'bt709', '-color_trc', 'bt709', '-color_primaries', 'bt709', '-movflags', '+faststart', w / name], check=True)
    check_format(w / name)
    if not editor_media.exists():
        os.link(w / name, editor_media)
    assert os.path.samefile(w / name, editor_media)
    (w / 'edits.json').write_text(json.dumps([[start, stop, name, '', 0]], ensure_ascii=False), 'utf8')
    jsx = (previous / 'install.jsx').read_text('utf-8-sig').replace(previous.name, w.name)
    jsx = jsx.replace("previous[0].name!=='第七节_纸面比较两点的潮汐速度.mp4'",
                      "previous[0].projectItem.getMediaPath()!==File(media+'第七节_白方块软化与气凝胶_环绕远景_14度.mp4').fsName")
    jsx = jsx.replace('新增画面及参数轨', '新增过渡')
    (w / 'install.jsx').write_text(jsx, 'utf-8-sig')
    jsx = (previous / 'relink.jsx').read_text('utf-8-sig').replace(previous.name, w.name)
    jsx = jsx.replace('14度机位修改前.prproj', '替换原版材质前.prproj').replace('14度', '原版材质')
    (w / 'relink.jsx').write_text(jsx, 'utf-8-sig')
    jsx = (previous / 'preview.jsx').read_text('utf-8-sig').replace(previous.name, w.name)
    jsx = jsx.replace('121682', str(stop)).replace('121289', str(start)).replace('premiere-14deg-review.mp4', review.name)
    (w / 'preview.jsx').write_text(jsx, 'utf-8-sig')


if __name__ == '__main__':
    prepare()
