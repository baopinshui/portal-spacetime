from examine import *
goal=json.loads((D/'target.json').read_text('utf8'))
assert caps==lines==goal and strip_brackets(''.join(old_doc))==''.join(goal)
assert [x.splitlines()[2] for x in srt.read_text('utf-8-sig').strip().split('\n\n')]==lines
assert starts[257]==ends[256]==72868 and len(caps)==490
old_xml=X.fromstring(gzip.decompress((D/'before-close.prproj').read_bytes()))
new_xml=X.fromstring(gzip.decompress(project.read_bytes()))
for t in ('VideoClipTrack','VideoClipTrackItem','AudioClipTrack','AudioClipTrackItem','VideoTransitionTrackItem','AudioTransitionTrackItem'):
 assert [X.tostring(v) for v in old_xml.findall(t)]==[X.tostring(v) for v in new_xml.findall(t)]
print('490 source screens match both Word drafts, SRT and Premiere. 226-frame gap closed, video and audio track items identical.')
