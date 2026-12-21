from pathlib import Path
from collections import Counter
import gzip
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from render import folder, names, previous

shared = folder.parent / 'chapter-six-intuition'
sys.path.insert(0,str(shared))
from captions import captions

def tracks(path):
    root = ET.fromstring(gzip.decompress(path.read_bytes()))
    ids = {e.get('ObjectID'):e for e in root}
    uids = {e.get('ObjectUID'):e for e in root}
    clips = []
    for seq in root.findall('Sequence'):
        for group in seq.findall('TrackGroups/TrackGroup/Second'):
            for link in ids[group.get('ObjectRef')].findall('TrackGroup/Tracks/Track'):
                track = uids[link.get('ObjectURef')]
                for tag in ('ClipItems','TransitionItems'):
                    for entry in track.findall('.//'+tag+'/TrackItems/TrackItem'):
                        item = ids[entry.get('ObjectRef')].find('.//TrackItem')
                        clips.append((seq.findtext('Name'),track.tag,link.get('Index'),tag,
                                      int(item.findtext('Start') or 0),int(item.findtext('End') or 0)))
    return Counter(clips)

old = folder/'before-word-onsets.prproj'
project = previous.root/'剪辑/传送门.prproj'
rows = tracks(old)
cuts = [112657,112948,113147]
for name,a,b in zip(names,cuts,cuts[1:]):
    media_file = previous.media/(name+'.mp4')
    probe = subprocess.check_output([str(previous.ff.with_name('ffprobe.exe')),'-v','error',
        '-count_frames','-select_streams','v:0','-show_entries','stream=width,height,avg_frame_rate,nb_read_frames',
        '-of','json',str(media_file)])
    stream = json.loads(probe)['streams'][0]
    assert (stream['width'],stream['height'],stream['avg_frame_rate'],int(stream['nb_read_frames']))==(1920,1080,'60/1',b-a)
assert rows == tracks(project)
assert captions(old) == captions(project)
print('Verified both Premiere cuts, all caption timings, and all 490 encoded frames.')
