const fs=require('node:fs')
const script=fs.readFileSync('public/drive.js','utf8')
const html=fs.readFileSync('index.html','utf8').replace('<script src=drive.js></script>',()=>'<script>'+script.replace(/<\/script/gi,'<\\/script')+'</script>')
fs.writeFileSync('Kairo.html',html+'\n<!-- Three.js\n'+fs.readFileSync('THREE-LICENSE.txt','utf8')+'\n-->')
fs.copyFileSync('Kairo.html','public/Kairo.html')
fs.copyFileSync('public/drive.js','drive.js')
const assert=require('node:assert/strict')
assert.ok(html.includes('<script>')&&!html.includes('<script src=drive.js>'))
for(const file of ['drive.js','Kairo.html','index.html']){
 assert.ok(fs.readFileSync(file).equals(fs.readFileSync('public/'+file)),file+' is stale')
}
