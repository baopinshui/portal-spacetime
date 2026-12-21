# coding: utf-8
import json,re
from media import w,folder,bg,left,right,marks,mathclip,desk
start,end=99946,103236
F=lambda k:start+k
table=[[0,F(0),end,bg],[1,F(0),F(2738),left],[2,F(608),F(2738),right],[3,F(435),F(2738),marks],[4,F(1072),F(1732),mathclip],[4,F(1732),F(2101),desk]]
checks=[-1,0,42,190,350,473,650,733,808,994,1120,1478,1681,1811,1990,2160,2680,2696,2748,2910,3075,3289]
prior=w.parent/'chapter-six-compound-motion'
s=(prior/'install.jsx').read_text('utf-8-sig').replace(prior.name,w.name).replace('start=99299,end=99946','start=99946,end=103236').replace('at(0,98492)','at(0,99299)').replace('第六节_薄门的纯法向平动加速_修正求交.mp4','第六节_复合运动的有限厚度门.mp4')
s=re.sub(r'var table=\[.*?;',lambda _: 'var table='+json.dumps(table,ensure_ascii=False)+';',s)
helpers="""
 function fx(clip,name){for(var j=0;j<clip.components.numItems;j++){var f=clip.components[j];if(f.matchName===name)return f;}throw Error('Effect '+name);}
 function time(ticks){var t=new Time();t.ticks=String(ticks);return t;}
 function key(c,p,k,v){var t=time(Number(c.inPoint.ticks)+(start+k-c.start.ticks/T)*T);
   if(!p.isTimeVarying())p.setTimeVarying(true);p.addKey(t);p.setValueAtKey(t,v,false);}
 function blend(x){return x*x*x*(10+x*(-15+6*x));}
 function curve(c,p,keys){
   var j,k;
   for(j=0;j<keys.length;j++){var r=keys[j];key(c,p,r[0],r[1]);if(j===keys.length-1)break;
     var n=keys[j+1];if(String(n[1])===String(r[1]))continue;
     for(k=r[0]+5;k<n[0];k+=5){var u=blend((k-r[0])/(n[0]-r[0]));
        var v=r[1] instanceof Array?[r[1][0]+(n[1][0]-r[1][0])*u,r[1][1]+(n[1][1]-r[1][1])*u]:r[1]+(n[1]-r[1])*u;
        key(c,p,k,v);
     }
   }
 }
 function alpha(c,ks){curve(c,fx(c,'AE.ADBE Opacity').properties[0],ks);}
 function place(c,a,b,x){
    var m=fx(c,'AE.ADBE Motion').properties;
    curve(c,m[0],[[a,[.5,.5]],[b,[x/1920,525/1080]]]);
    curve(c,m[1],[[a,100],[b,60]]);
 }
 function soften(c,idx,ks){
    var qt=qe.project.getActiveSequence().getVideoTrackAt(table[idx][0]),qb=null;
    for(var j=0;j<qt.numItems;j++){var q=qt.getItemAt(j);if(q&&q.start&&q.start.ticks===c.start.ticks&&q.end.ticks===c.end.ticks)qb=q;}
    if(!qb)throw Error('找不到要虚化的片段 '+c.name);
    qb.addVideoEffect(blurEffect);
    var f=fx(c,'AE.ADBE Gaussian Blur 2').properties;
    f[1].setValue(refProps[1].getValue(),false);f[2].setValue(refProps[2].getValue(),false);
    curve(c,f[0],ks);
 }
"""
s=s.replace(' var items=[],placed=[]',helpers+"""
 var example=null;
 for(var ii=0;ii<s.videoTracks[0].clips.numItems;ii++){
    var candidate=s.videoTracks[0].clips[ii];
    if(candidate.name.indexOf('右屏展开与静态环绕A门')>=0)example=candidate;
 }
 if(!example||s.videoTracks.numTracks<5)throw Error('缺少虚化参考或前景轨道');
 var ref=fx(example,'AE.ADBE Gaussian Blur 2'),refProps=ref.properties;
 app.enableQE();var blurEffect=qe.project.getVideoEffectByName(ref.displayName);
 if(!blurEffect)throw Error('无法加载参考片段的高斯模糊');
 var items=[],placed=[]""")
s=s.replace('}s.setPlayerPosition(pos);save();',"""}
   soften(placed[0],0,[[0,0],[42,42],[2696,42],[2738,0]]);
   var idx;
   for(idx=1;idx<=3;idx++)soften(placed[idx],idx,[[table[idx][1]-start,0],[1072,0],[1103,42],[2101,42],[2136,0]]);
   place(placed[1],395,451,487);place(placed[2],662,740,1433);
   var fades=[[1072,100],[1103,33],[1715,33],[1748,0],[2084,0],[2136,100],[2696,100],[2737,0]];
   alpha(placed[1],[[0,0],[32,100]].concat(fades));
   alpha(placed[2],[[608,0],[627,100]].concat(fades));
   alpha(placed[3],[[435,100],[603,100],[619,0],[698,0],[733,100]].concat(fades));
   alpha(placed[4],[[1072,0],[1100,100],[1713,100],[1731,0]]);
   alpha(placed[5],[[1732,0],[1753,100],[2082,100],[2100,0]]);
   s.setPlayerPosition(pos);save();""")
(w/'install.jsx').write_text(s,'utf-8-sig')
s=(prior/'proof.jsx').read_text('utf-8-sig').replace(prior.name,w.name)
s=re.sub(r'var frames=\[.*?\]',lambda _: 'var frames='+str([F(i) for i in checks]),s)
(w/'program').mkdir(exist_ok=True);(w/'proof.jsx').write_text(s,'utf-8-sig')

