(function () {
    var project = app.project, sequence = project.activeSequence, ticks = 4233600000;
    var workspace = 'D:/传送门/', dir = workspace + 'tmp/chapter-seven-red-wave/';
    var original = File(workspace + '剪辑/传送门.prproj'), media = workspace + '剪辑/视频/';
    if (!sequence || sequence.name !== '传送门' || Number(sequence.timebase) !== ticks || project.path !== original.fsName) throw Error('工程或序列有变');
    var manifest = File(dir + 'swap.json');
    manifest.encoding = 'UTF-8';
    if (!manifest.open('r')) throw Error('未找到剪辑表');
    var rows = JSON.parse(manifest.read()); manifest.close();
    var work = [];
    for (var i = 0; i < rows.length; i++) {
        var row = rows[i];
        if (row[4] !== 0) continue;
        var file = File(media + row[2]), name = "第七节_气凝胶分为黏液块与玻璃_原版材质.mp4", old = File(media + name);
        if (old.fsName === file.fsName || !file.exists) throw Error('缺少原版材质素材 ' + row[2]);
        var found = [];
        for (var j = 0; j < sequence.videoTracks[0].clips.numItems; j++) {
            var c = sequence.videoTracks[0].clips[j];
            if (Math.round(Number(c.start.ticks)/ticks) === row[0] && Math.round(Number(c.end.ticks)/ticks) === row[1]) found.push(c);
        }
        if (found.length !== 1) throw Error('剪辑点有变 ' + row[2]);
        var clip = found[0], item = clip.projectItem;
        if (item.getMediaPath() === file.fsName) continue;
        if (item.getMediaPath() !== old.fsName || !item.canChangeMediaPath()) throw Error('原画面有变 ' + name);
        var uses = 0;
        for (var s = 0; s < project.sequences.numSequences; s++) {
            var tracks = project.sequences[s].videoTracks;
            for (var v = 0; v < tracks.numTracks; v++) {
                var clips = tracks[v].clips;
                for (var k = 0; k < clips.numItems; k++) {
                    if (clips[k].projectItem && clips[k].projectItem.nodeId === item.nodeId) uses++;
                }
            }
        }
        if (uses !== 1) throw Error('素材另有引用 ' + name);
        work.push({item:item, clip:clip, old:old, fresh:file, span:row[1]-row[0]});
    }
    if (!work.length) return '此段已使用原版材质素材';
    function save() { var ok = project.save(); if (ok !== true && ok !== 0) throw Error('保存失败'); }
    var backup = File(dir + '替换原版材质前.prproj');
    save(); if (!backup.exists && !original.copy(backup.fsName)) throw Error('备份失败');
    var done = [];
    try {
        for (var i = 0; i < work.length; i++) {
            var w = work[i]; done.push(w);
            w.item.changeMediaPath(w.fresh.fsName, true); w.item.name=w.fresh.displayName; w.clip.name=w.fresh.displayName;
            if (w.item.getMediaPath() !== w.fresh.fsName || Math.round(Number(w.item.getOutPoint(1).ticks)/ticks) !== w.span) throw Error('重新链接失败 ' + w.fresh.displayName);
        }
        save();
    } catch (error) {
        for (var d = done.length-1; d >= 0; d--) done[d].item.changeMediaPath(done[d].old.fsName, true);
        save(); throw error;
    }
    return '已在原剪点换入 ' + work.length + ' 段原版材质画面';
})()
