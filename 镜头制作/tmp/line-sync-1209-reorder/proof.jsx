﻿(function(){var p=app.project,s=p.activeSequence,T=4233600000;
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门')throw Error('工程不符');
 var pos=s.getPlayerPosition().ticks;app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(T);
 var check=[[1, "第七节_无限下落_桌面叠化上下门.mp4", 123641, 123945], [1, "第七节_匀加速双门与重力对照.mp4", 123945, 124275], [1, "第七节_低速双门逆时针环绕与虚焦.mp4", 124275, 125331], [1, "第七节_低速上下门间俯视自由落体.mp4", 125331, 125730], [1, "第七节_自由落体右推桌面黄蓝双线.mp4", 125730, 125792], [1, "第七节_路径积分与多值引力势.mp4", 125792, 126564], [1, "第七节_单值势的纸面数值解与力线.mp4", 126564, 127002], [1, "第七节_势图虚焦接续自由落体.mp4", 127002, 127636], [1, "第七节_恢复连续加速下坠.mp4", 127636, 128140], [2, "第七节_无限下落_答案小窗淡出.mov", 123641, 123663], [2, "第七节_无限下落_引力演示小窗.mov", 123666, 123945], [2, "第七节_重力箭头与等号.mov", 123945, 124566], [2, "第七节_静止双门参数与重力箭头.mov", 124566, 124726], [2, "第七节_自由落体相机参数随画面退出.mov", 125331, 125792], [2, "第七节_持续下坠参数.mov", 127636, 128140], [3, "第七节_引力演示小窗退场.mov", 123945, 123991], [3, "第七节_无限下落与单值引力势_原片双窗.mov", 124726, 125331], [3, "第七节_引力势对照双窗淡出.mov", 125331, 125359], [3, "第七节_双门同步转动回放_第五节21分11秒.mov", 127002, 127662]];
 for(var i=0;i<check.length;i++){var h=check[i],cs=s.videoTracks[h[0]-1].clips,ok=false;
 for(var k=0;k<cs.numItems;k++){var c=cs[k];if(c.name===h[1]&&Number(c.start.ticks)===h[2]*T&&Number(c.end.ticks)===h[3]*T){ok=true;break;}}
 if(!ok)throw Error('track mismatch '+h[1]);}
 var samples=[125133,125780,126363,127280];try{for(var j=0;j<samples.length;j++){var tm=new Time();tm.ticks=String((samples[j]+859)*T);q.exportFramePNG(tm.getFormatted(step,108),File('D:/传送门/tmp/chapter-seven-potential/pr-'+samples[j]+'.png').fsName);}}finally{s.setPlayerPosition(pos);}
 return 'PROOF '+pos;})();

