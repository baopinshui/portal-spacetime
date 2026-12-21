from collections import Counter
import gzip
import os
import subprocess as sp
import sys
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image
from finish import background, parameters, foreground, old, media, w, root, origin, start, join, focus, end


def contents(path):
    doc=ET.fromstring(gzip.decompress(path.read_bytes()))
    ids={x.get('ObjectID'):x for x in doc}
    unique={x.get('ObjectUID'):x for x in doc}
    result=Counter()
    for seq in doc.findall('Sequence'):
        for group in seq.findall('TrackGroups/TrackGroup/Second'):
            for ref in ids[group.get('ObjectRef')].findall('TrackGroup/Tracks/Track'):
                track=unique[ref.get('ObjectURef')]
                for kind in ['ClipItems','TransitionItems']:
                    for entry in track.findall('.//'+kind+'/TrackItems/TrackItem'):
                        obj=ids[entry.get('ObjectRef')]
                        tr=obj.find('.//TrackItem')
                        label=obj.find('.//SubClip')
                        item=ids[label.get('ObjectRef')].findtext('Name') if label is not None and label.get('ObjectRef') else ''
                        key=(seq.findtext('Name'),track.tag,int(ref.get('Index')),kind,
                             int(tr.findtext('Start') or 0),int(tr.findtext('End')),item)
                        result[key]+=1
    return result


def video_row(v,a,b,name):
    return ('传送门','VideoClipTrack',v,'ClipItems',a*4233600000,b*4233600000,name)


def alpha(path,k):
    raw=sp.check_output([old.ff,'-v','error','-ss',str(k/60),'-i',path,'-frames:v','1',
                         '-pix_fmt','rgba','-f','rawvideo','-'])
    return Image.frombytes('RGBA',old.size,raw)


def reduced(im):
    # Captions are authored in PR and are independently checked against the saved project.
    return np.array(im.convert('RGB').crop((0,0,1920,943)).resize((480,236),Image.Resampling.BOX),float)


def linear_composite(base,layer):
    def linear(value):
        return np.where(value<=.04045,value/12.92,((value+.055)/1.055)**2.4)
    bg=np.asarray(base.convert('RGB'),dtype=np.float32)/255
    fg=np.asarray(layer,dtype=np.float32)/255
    mix=linear(bg)*(1-fg[:,:,3:])+linear(fg[:,:,:3])*fg[:,:,3:]
    encoded=np.where(mix<=.0031308,12.92*mix,1.055*mix**(1/2.4)-.055)
    return Image.fromarray(np.rint(encoded*255).astype(np.uint8))


def verify():
    sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
    from captions import captions
    before=w/'剪辑前.prproj'
    project=root/'剪辑/传送门.prproj'
    initial,final=contents(before),contents(project)
    main,hud=old.names[:2]
    assert initial-final == Counter([video_row(0,origin,join,main)])
    assert final-initial == Counter([video_row(0,origin,start,main),video_row(0,start,end,background),
                                    video_row(1,join,focus,parameters),video_row(2,focus,end,foreground)])
    lines=captions(project)
    assert lines==captions(before)
    assert [a for a,b,txt in lines if focus<=a<end]==[focus,124021,124325]
    path=w/'review.mp4'
    preview_start=start-60
    old.probe(path,end-preview_start)
    errors=[]
    for a in [start-1,start,start+108,join-1,join,focus-1,focus,focus+17,124021,124325,end-1]:
        im=old.read_one(media/(main if a<start else background),a-(origin if a<start else start)).convert('RGBA')
        if a<join:
            im.alpha_composite(alpha(media/hud,a-origin))
        elif a<focus:
            im.alpha_composite(alpha(media/parameters,a-join))
        else:
            # Premiere blends the translucent source in linear light.
            im=linear_composite(im,alpha(media/foreground,a-focus))
        shown=old.read_one(path,a-preview_start)
        err=np.abs(reduced(im)-reduced(shown)).mean()
        assert err<5,(a,err)
        errors.append(round(float(err),2))
    dest=root/'视频输出/低速双门环绕与引力势双窗.mp4'
    if not dest.exists():os.link(path,dest)
    assert os.path.samefile(dest,path)
    print('saved tracks, captions, 1116 exported frames and sampled image errors verified',errors)


if __name__=='__main__':
    verify()
