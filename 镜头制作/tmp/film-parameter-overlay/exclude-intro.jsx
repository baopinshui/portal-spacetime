(function () {
    var p = app.project, s = p.activeSequence, ticks = 4233600000;
    var root = Folder('D:/传送门'), project = File(root.fsName + '/剪辑/传送门.prproj');
    if (p.path !== project.fsName || !s || s.name !== '传送门' || Number(s.timebase) !== ticks) throw Error('工程或序列不符');
    var mediaDir = Folder(root.fsName + '/剪辑/视频/v3.3场景参数').fsName;
    var work = Folder(root.fsName + '/tmp/film-parameter-overlay');
    var title = null, hud = null, allTracks = [], i, j, tr, c;
    function isHUD(c) {
        var src = c.projectItem.getMediaPath();
        return src && File(src).parent.fsName === mediaDir;
    }
    for (i = 0; i < s.videoTracks.numTracks; i++) {
        tr = s.videoTracks[i];
        allTracks.push(tr);
        for (j = 0; j < tr.clips.numItems; j++) {
            c = tr.clips[j];
            if (c.name === '第一节_惯性传送门与嵌入构造.mov') {
                if (title) throw Error('重复的第一节片头');
                title = c;
            }
            if (isHUD(c)) {
                if (hud && hud.id !== tr.id) throw Error('参数在多个轨道上');
                hud = tr;
            }
        }
    }
    if (!title || !hud) throw Error('找不到第一节标题或参数轨');
    for (i = 0; i < s.audioTracks.numTracks; i++) allTracks.push(s.audioTracks[i]);
    var cutoff = Number(title.end.ticks), pending = [], removed = [], keep = [];
    function key(clip) {
        return [clip.nodeId, clip.projectItem.nodeId, clip.start.ticks, clip.end.ticks, clip.inPoint.ticks, clip.outPoint.ticks].join('|');
    }
    for (i = 0; i < allTracks.length; i++) {
        tr = allTracks[i];
        for (j = 0; j < tr.clips.numItems; j++) {
            c = tr.clips[j];
            if (tr === hud && isHUD(c) && Number(c.start.ticks) < cutoff) {
                if (Number(c.end.ticks) > cutoff) throw Error('有参数片段跨过正文起点');
                pending.push(c);
                removed.push({a:Number(c.start.ticks)/ticks, b:Number(c.end.ticks)/ticks, path:c.projectItem.getMediaPath()});
            } else keep.push(key(c));
        }
    }
    var position = s.getPlayerPosition().ticks, initial = hud.clips.numItems;
    function save() { var r = p.save(); if (r !== true && r !== 0) throw Error('无法保存工程'); }
    save();
    var backup = File(work.fsName + '/before-intro-exclusion-' + new Date().getTime() + '.prproj');
    if (!project.copy(backup.fsName)) throw Error('无法备份原工程');
    for (i = pending.length - 1; i >= 0; i--) pending[i].remove(false, false);
    var after = [];
    for (i = 0; i < allTracks.length; i++) {
        tr = allTracks[i];
        for (j = 0; j < tr.clips.numItems; j++) {
            c = tr.clips[j];
            if (tr === hud && isHUD(c) && Number(c.start.ticks) < cutoff) throw Error('片头仍有参数');
            after.push(key(c));
        }
    }
    if (after.join('\n') !== keep.join('\n') || hud.clips.numItems !== initial-removed.length) throw Error('原有剪辑点发生变化');
    if (position !== s.getPlayerPosition().ticks) s.setPlayerPosition(position);
    save();
    var result = {cutoff:cutoff/ticks, removed:removed, remaining:hud.clips.numItems, backup:backup.fsName};
    var f = File(work.fsName+'/intro-exclusion.json'); f.encoding='UTF-8'; f.open('w'); f.write(JSON.stringify(result)); f.close();
    return JSON.stringify(result);
})()
