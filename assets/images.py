import os,json,base64
os.chdir(os.path.dirname(os.path.abspath(__file__)))
db={}
for cat in ('architecture','nature','dragon','vehicles','actors','district','rail','tokyo','commuter','pedestrians'):
 for k,v in json.load(open('cache/'+cat+'-views.json')).items():
  db[k]=[v,base64.b64encode(open('cache/'+k+'.webp','rb').read()).decode()]
open('images.js','w').write('export default '+json.dumps(db,separators=(',',':')))
