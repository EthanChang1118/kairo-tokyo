import os,struct,json,base64,zlib
os.chdir(os.path.dirname(os.path.abspath(__file__)))
allmodels={}
for cat in ('vehicles','architecture','nature','actors','dragon','district','rail','tokyo','commuter','pedestrians'):
 allmodels.update(json.load(open('cache/'+cat+'.json')))
buf=bytearray()
for name,m in allmodels.items():
 m['offset']=len(buf)
 buf.extend(open('cache/'+name+'.bin','rb').read())
 buf.extend(b'\0'*(-len(buf)%4))
print(len(buf),'bytes of mesh data')
data=zlib.compress(buf,9)
open('models.js','w').write('export const manifest='+json.dumps(allmodels)+'\nexport const payload="'+base64.b64encode(data).decode()+'"\n')
print('compressed',len(data))
