from sequence import *
old_name='第六节_双门复合运动接近A门.mp4'
script=(w.parent/'chapter-six-level-entry/relink.jsx').read_text('utf-8-sig').replace('chapter-six-level-entry',w.name)
script=script.replace("dir+'before.prproj'","dir+'before-final.prproj'")
script=script.replace('&&v===0&&','&&v===(row[0]===99946?0:4)&&')
helpers=s=(w/'install.jsx').read_text('utf-8-sig')
helpers=s[s.index(' function fx('):s.index(' function place(')]
alpha=s[s.index(' function alpha('):s.index(' function soften(')]
start_alpha=s.index('   var fades=')
actions=s[start_alpha:s.index('   alpha(placed[4]',start_alpha)]
script=script.replace(' var work=[],pos',' var start=99946;\n'+helpers+alpha+'\n var work=[],pos')
script=script.replace('   s.setPlayerPosition(pos);save();','''   var placed=[];
   for(var i=1;i<=3;i++){var clips=s.videoTracks[i].clips,f=[0,99946,100554,100381][i];
       for(var j=0;j<clips.numItems;j++)if(clips[j].start.ticks/T===f&&clips[j].end.ticks/T===102684)placed[i]=clips[j];
       if(!placed[i])throw Error('回顾画面缺少轨道 '+i);
   }
'''+actions+'   s.setPlayerPosition(pos);save();',1)
(w/'edits.json').write_text(json.dumps([[start,end,old_name,bg],[101018,101678,'第六节_两条闭路的局域度规.mov',mathclip]],ensure_ascii=False),'utf8')
(w/'finish.jsx').write_text(script,'utf-8-sig')

