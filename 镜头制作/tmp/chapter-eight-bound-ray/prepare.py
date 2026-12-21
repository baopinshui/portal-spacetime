from review import *
tmpl=(previous/'install.tmpl').read_text('utf8')
t=tmpl[:tmpl.index(' var all=')].replace(previous.name,w.name)
t+=f" var jobs={json.dumps(plan,ensure_ascii=False)},old={json.dumps(prev,ensure_ascii=False)},start={first},end={last};\n"
t+=tmpl[tmpl.index(' var ptr='):tmpl.index('   if(jobs.length')]
t+="""   if(jobs.length!==4||jobs[0][0]!==start||jobs[3][1]!==end||old[0]!==138635||old[1]!==start)throw Error('区间不符');
"""
t+=tmpl[tmpl.index('   var v,n,k;'):tmpl.index(' function checkUses()')].replace('a===137556','a===138635').replace('===580','===330').replace('matched=true;if(v===0)tail=c;','matched=true;')
t+=tmpl[tmpl.index(' function find(path)'):tmpl.index(' preflight();checkUses();')]
t+="""
 preflight();
 var backup=File(dir+'before-live.prproj');
 if(backup.exists)throw Error('已有备份');
 save();if(!project.copy(backup.fsName))throw Error('备份失败');
 try{
   gather();preflight();
   for(i=0;i<jobs.length;i++)for(j=0;j<2;j++)place(i,j);
   if(Number(s.end)!==total||s.getInPoint()!==markIn||s.getOutPoint()!==markOut)throw Error('序列总长或出入点有变');
   restore();save();
 }catch(e){
   for(i=added.length-1;i>=0;i--)added[i].remove(false,false);
   restore();save();throw e;
 }
 return ['saved',added.length,'clips',start,end,'CTI',ptr/T].join(' ');
})()
"""
assert 'checkUses' not in t and 'newFile' not in t
(w/'install.jsx').write_text(t,'utf-8-sig')
publish()
