// Regenerate authored examples from the read-only extraction of the line script.
const fs=require('fs'),path=require('path');const root=path.join(__dirname,'..'),source=JSON.parse(fs.readFileSync(path.join(__dirname,'manuscript.json'),'utf8'));
const params={R:2,a:.3,h:.12};
function weight(text){let n=0;for(const ch of text.replace(/\([^)]*\)|（[^）]*）/g,'')){if(/[A-Za-z]/.test(ch))n+=.5;else if(/[\p{L}\p{N}\p{Sm}]/u.test(ch))n++;}return n;}
function make(id,kind,title,first,last,extra={}){const lines=source.paragraphs.filter(p=>p.paragraph>=first&&p.paragraph<=last);let elapsed=0;const narration=lines.map(p=>{const start=elapsed;elapsed+=(weight(p.text)/4.6+.5);return {...p,start:Math.round(start*60)/60,end:Math.round(elapsed*60)/60};});return {id,kind,title,duration:Math.round(elapsed*60)/60,sourceParagraphs:lines.map(p=>p.paragraph),narration,...extra};}
const shots=[];function add(shot,keys){if(keys)shot.keys=keys.map(k=>({...k,t:Math.round(k.t*shot.duration*60)/60}));shots.push(shot);}
add(make('requirements','requirements','先确定门的几何性质',11,18),[{t:0,angles:[0,0,0]},{t:1,angles:[12,0,0]}]);
add(make('surface-in-space','construction','从三维空间中的二维曲面开始',19,20,{note:['图中的曲面是二维的；观察它的嵌入空间是三维的']}),[{t:0,cut:0,join:0,angles:[-22,0,0],h:.025},{t:1,cut:0,join:0,angles:[12,0,0],h:.12}]);
add(make('two-planes','construction','两层平直空间',21,21,{note:['A：W = −h     B：W = +h']}),[{t:0,cut:0,join:0,angles:[12,0,0]},{t:1,cut:0,join:0,angles:[0,0,0]}]);
add(make('cut-and-connect','construction','挖出跑道孔，用半圆连接边缘',22,22,{note:['连接圆半径 h；每个边界点沿半圆从 A 到 B']}),[{t:0,cut:0,join:0},{t:.42,cut:1,join:0},{t:.55,cut:1,join:0},{t:.95,cut:1,join:1},{t:1,cut:1,join:1}]);
add(make('cylinder-and-rim','regions','直边连出柱面，曲边连出环面',23,24),[{t:0,angles:[0,0,0]},{t:1,angles:[-16,8,0]}]);
add(make('bend-paper','paper','把平纸弯成柱面',25,26,{params:{R:1.2,a:.9,h:.55}}),[{t:0,fold:0,eye:[2,-6,3]},{t:.2,fold:0},{t:.7,fold:1},{t:1,fold:1}]);
add(make('flat-passage','paper','在柱面上穿行',27,30,{params:{R:1.2,a:.9,h:.55},subtitle:'弯曲外形与内禀曲率是不同的量'}),[{t:0,fold:1,angles:[0,0,0]},{t:.7,fold:1,angles:[18,0,0]},{t:1,fold:0,angles:[0,0,0]}]);
add(make('induced-metric','metric','从嵌入求诱导度规',31,32),[{t:0,angles:[0,0,0]},{t:1,angles:[8,0,0]}]);
add(make('uniform-time','time','给空间度规加入统一流逝的时间',33,36),[{t:0},{t:1}]);
add(make('same-spatial-geodesic','time','不同因果类型，共用空间测地线',37,38,{geodesics:true}),[{t:0},{t:1}]);
add(make('geometry-and-matter','energy','由度规讨论能动张量',39,43),[{t:0,angles:[0,0,0]},{t:1,angles:[10,0,0]}]);
add(make('rotate-to-four-space','revolve','沿入口法向旋转：二维类比提升为三维空间',46,50,{subtitle:'再加入时间：4+1d 平直背景中的 3+1d 超曲面'}),[{t:0,sweep:0,projection4D:60,eye:[3,-6,3.2]},{t:.12,sweep:0},{t:.75,sweep:1,projection4D:60},{t:1,sweep:1,projection4D:30}]);
add(make('radius-R','parameters','R：门入口半径',51,51,{measure:'R',note:['R 是跑道直边长度的一半']}),[{t:0,R:2},{t:.5,R:2.4},{t:1,R:2}]);
add(make('half-thickness-a','parameters','a：三维空间中的半厚度',52,52,{measure:'a',note:['2a 是二维类比中跑道的宽度']}),[{t:0,a:.3},{t:.5,a:.4},{t:1,a:.3}]);
add(make('half-depth-h','parameters','h：四维方向上的半间隔',53,54,{measure:'h',note:['两层相隔 2h；连接半圆的半径为 h']}),[{t:0,h:.12},{t:.55,h:.21},{t:.9,h:.12},{t:1,h:.12,overlay:0}]);
const bridgeDiagram={fullSurface:true,keys:[{t:0,expand:1,unfold:1,dim:1,angles:[0,0,0],eye:[3,-6,3.2],zoom:1,marker:[.8,-.3,-.12]}]};
// Hide the final independent observer during the cut by positioning it exactly
// as in the supplied continuation. No UI, titles or captions enter this frame.
shots.push({id:'handoff','kind':'bridge',title:'衔接至传送门模拟器',duration:2,sourceParagraphs:[],narration:[],diagram:bridgeDiagram});
const doc={version:'portal-embedding-1',fps:60,width:1920,height:1080,params,source:{file:source.source,sha256:source.sha256,firstParagraph:11,lastParagraph:54,cutoff:source.cutoffText},shots};
fs.writeFileSync(path.join(root,'examples/embedding-lesson.json'),JSON.stringify(doc,null,2)+'\n');
const seed=JSON.parse(fs.readFileSync(path.join(root,'examples/multi-camera-orbit.json'),'utf8')).scene;
seed.settings={...seed.settings,doppler:false,colorShift:false,tint:false};
const bridge={version:'portal-studio-1',scene:seed,timeline:{fps:60,width:1920,height:1080,shots:[{id:'embedding-to-live-scene',kind:'physics',duration:8,diagram:{fullSurface:true,keys:[
 {...bridgeDiagram.keys[0],t:0},{t:2,expand:1,unfold:1,dim:1},{t:5,expand:0,unfold:0,dim:0},{t:8,expand:0,unfold:0,dim:0}
]}}]}};
fs.writeFileSync(path.join(root,'examples/embedding-to-portal.json'),JSON.stringify(bridge,null,2)+'\n');
console.log('Generated',shots.length,'chapters,',shots.reduce((s,x)=>s+x.duration,0).toFixed(2),'seconds; cutoff excluded.');
const test={version:'portal-embedding-1',fps:60,width:1920,height:1080,params:{R:2,a:.7,h:.45},source:{note:'独立构造测试；不对应讲稿或时间轨道'},shots:[{
 id:'white-planes-to-colored-portal',kind:'construction',title:'构建二维传送门',duration:40,
 keys:[{t:0,cut:0,join:0,connectSweep:0,paint:0,dimensionOpacity:0,angles:[0,0,0],zoom:1.45,planeOpacity:1},
 {t:3,cut:0},{t:7,cut:1},{t:8,join:0},{t:11,join:1,planeOpacity:.6},{t:12,connectSweep:0},{t:19,connectSweep:1},{t:20,dimensionOpacity:0},{t:22,dimensionOpacity:1},{t:25,dimensionOpacity:1},{t:27,dimensionOpacity:0},
 {t:33,paint:0},{t:37,paint:1,planeOpacity:1},{t:40,paint:1}],
 geodesicLines:[
 {type:'meridian',u:.375,start:25,drawDuration:3,color:'#ff759c',width:5},
 {type:'meridian',u:.18,start:26,drawDuration:3,color:'#8fffe0',width:5},
 {type:'cylinder',from:[.53,.08],to:[.69,.92],start:27,drawDuration:3,color:'#81cfff',width:5},
 {type:'neck',u:0,start:28,drawDuration:5,color:'#ffee8c',width:5}
 ]
}]};
fs.writeFileSync(path.join(root,'examples/embedding-construction-test.json'),JSON.stringify(test,null,2)+'\n');
