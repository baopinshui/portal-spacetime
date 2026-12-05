const fs=require('fs'),path=require('path'),root=path.join(__dirname,'..');
let html=fs.readFileSync(path.join(__dirname,'shell.html'),'utf8');
const files=['studio/core.js','studio/diagram.js','studio/webm.js','embedding/model.js','embedding/paper-film.js','embedding/desk.js','embedding/paper-render.js','embedding/render.js','embedding/app.js'];
const scripts=files.map(file=>'<script data-source="'+file+'">\n'+fs.readFileSync(path.join(root,file),'utf8').replace(/<\/script/gi,'<\\/script')+'\n</script>').join('\n');
const lesson=fs.readFileSync(path.join(root,'examples/embedding-lesson.json'),'utf8').replace(/</g,'\\u003c'),handoff=fs.readFileSync(path.join(root,'examples/embedding-to-portal.json'),'utf8').replace(/</g,'\\u003c');
const film=fs.readFileSync(path.join(root,'examples/embedding-paper-film.json'),'utf8').replace(/</g,'\\u003c');
html=html.replace('<!-- DATA -->','<script type="application/json" id="paper-data">'+film+'</script>\n<script type="application/json" id="lesson-data">'+lesson+'</script>\n<script type="application/json" id="handoff-data">'+handoff+'</script>').replace('<!-- SCRIPTS -->',()=>scripts);
fs.writeFileSync(path.join(root,'portal_embedding_studio.html'),html);console.log('Built standalone portal_embedding_studio.html');
