(function () {
    var project = app.project, sequence = project.activeSequence, ticks = 4233600000;
    var folder = 'D:/传送门/tmp/side-label-clearance/';
    function read(name) {
        var file = File(folder + name + '.json');
        file.encoding = 'UTF-8';
        if (!file.open('r')) throw Error(name);
        var value = JSON.parse(file.read());
        file.close();
        return value;
    }
    var old = read('before'), plan = read('updated'), tr = sequence.videoTracks[1];
    if (sequence.name !== '传送门' || sequence.timebase != ticks || tr.isMuted() ||
        old.length !== plan.length || tr.clips.numItems !== plan.length) throw Error('项目状态已变');
    var root = project.rootItem, bin, changed = [], imports = [], j;
    for (j = 0; j < root.children.numItems; j++)
        if (root.children[j].name === 'v3.3 场景参数') bin = root.children[j];
    if (!bin) throw Error('找不到侧标素材箱');
    for (j = 0; j < plan.length; j++) {
        var c = tr.clips[j], n = plan[j], file = File(n.path);
        if (c.start.ticks/ticks !== n.a || c.end.ticks/ticks !== n.b ||
            File(c.projectItem.getMediaPath()).fsName !== File(old[j].path).fsName || !file.exists)
            throw Error('轨道与清单不符 ' + j);
        if (n.path === old[j].path) continue;
        changed.push(j);
        if (!root.findItemsMatchingMediaPath(file.fsName,1).length) imports.push(file.fsName);
    }
    function save() {
        var result = project.save();
        if (result !== true && result !== 0) throw Error('项目保存失败');
    }
    save();
    if (!File(project.path).copy(folder + 'before-' + Date.now() + '.prproj')) throw Error('备份失败');
    if (imports.length && !project.importFiles(imports,true,bin,false)) throw Error('素材导入失败');
    var masters = [];
    for (j = 0; j < changed.length; j++) {
        n = plan[changed[j]];
        var matches = root.findItemsMatchingMediaPath(File(n.path).fsName,1);
        if (matches.length !== 1) throw Error('导入文件不唯一 ' + n.path);
        var master = matches[0], length = n.b - n.a;
        if (length === 1) {
            var time = new Time();
            time.ticks = String(Number(master.getInPoint(1).ticks) + ticks);
            master.setOutPoint(time.seconds,1);
        }
        if (Math.abs((master.getOutPoint(1).ticks-master.getInPoint(1).ticks)/ticks-length)>.01)
            throw Error('素材时长不符 ' + n.a);
        masters.push(master);
    }
    for (j = 0; j < changed.length; j++) {
        var index = changed[j];
        n = plan[index];
        c = tr.clips[index];
        var pos = c.components[1].properties[0].getValue(), scale = c.components[1].properties[1].getValue();
        c.remove(false,false);
        tr.overwriteClip(masters[j],String(n.a*ticks));
        c = tr.clips[index];
        if (c.start.ticks/ticks !== n.a || c.end.ticks/ticks !== n.b ||
            c.projectItem.nodeId !== masters[j].nodeId) throw Error('侧标替换失败 ' + n.a);
        c.components[1].properties[0].setValue(pos,false);
        c.components[1].properties[1].setValue(scale,false);
    }
    save();
    return changed.length + ' labels saved in ' + project.path;
})()
