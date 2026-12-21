(function(){var f=File("D:/传送门/剪辑/传送门.prproj"),pos=File("D:/传送门/tmp/chapter-seven-dust-sweep/local-strain/position.txt");app.openDocument(f.fsName,true,true,true,true);var p=app.project,s=p.activeSequence;if(p.path!==f.fsName||!s||s.name!=="传送门")throw Error("open failed");pos.open("r");var t=pos.read();pos.close();s.setPlayerPosition(t);return "OPEN "+s.getPlayerPosition().ticks;})();

