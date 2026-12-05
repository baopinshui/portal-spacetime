(function(){var p=app.project,s=p.activeSequence; if(!s||p.path!==File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!=="传送门")throw Error("project mismatch");var t=s.getPlayerPosition().ticks;var f=File("D:/传送门/tmp/chapter-five-v33-handoff/slow-2042/position.txt");f.open("w");f.write(t);f.close();var saved=p.save();if(saved!==0&&saved!==true)throw Error("save failed");p.closeDocument(0,0);return "CLOSED";})();


