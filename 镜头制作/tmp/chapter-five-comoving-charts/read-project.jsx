(function(){
    var p=app.project,s=p.activeSequence;
    return p.path+' | '+s.name+' | '+s.videoTracks[0].clips.numItems;
})();
