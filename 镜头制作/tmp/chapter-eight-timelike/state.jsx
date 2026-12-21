(function(){var p=app.project,s=p.activeSequence, r=[p.path,p.name, s?s.name:'none', p.sequences.numSequences];
for(var i=0;i<p.sequences.numSequences;i++){var q=p.sequences[i]; r.push([q.name,q.sequenceID,q.end/4233600000,q.getPlayerPosition().ticks/4233600000]);}
return r.join('\n');})()
