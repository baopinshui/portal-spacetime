(function(){var f=File("D:/传送门/剪辑/传送门.prproj"),pos=File("D:/传送门/tmp/chapter-five-cut-asides/position.txt");app.openDocument(f.fsName,true,true,true,true);var p=app.project,s=p.activeSequence;if(p.path!==f.fsName||!s||s.name!=="传送门")throw Error("open failed");pos.open("r");var t=pos.read();pos.close();var T=4233600000,f=Number(t)/T; if(f>=76019)t=String((f-1254)*T);else if(f>=74765)t=String(74765*T);s.setPlayerPosition(t);return "OPEN "+s.getPlayerPosition().ticks;})();



