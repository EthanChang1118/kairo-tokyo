import {screen,gradient} from './world.js'
const cache=new Map()
const merchants=[
 ['神田書房','KANDA BOOKS','#163c4f','#f3f1e8'],
 ['東京中央薬局','KUSURI','#196855','#ffffff'],
 ['喫茶 しらかば','COFFEE','#5c3122','#ffe6b9'],
 ['中央不動産','REAL ESTATE','#f2f0e5','#14438b'],
 ['千代田電機','CHIYODA','#b81c1a','#fffbef'],
 ['そば処 竹庵','SOBA','#272827','#fff8df'],
 ['古川商事','FURUKAWA','#123864','#ffffff'],
 ['小川歯科','DENTAL CLINIC','#e6f0eb','#006c7c'],
 ['日本橋メガネ','OPTICAL','#b91029','#fff7ee'],
 ['居酒屋 丸吉','MARUYOSHI','#f9e7b2','#26221c'],
 ['青空銀行','AOZORA','#eeeede','#163562'],
 ['八重洲カメラ','CAMERA','#1b273b','#f5f6f5']
]
function label(g,text,x,y,size,color,weight=700,max=2000){
 g.fillStyle=color;g.textAlign='center';g.textBaseline='middle'
 g.font=weight+' '+size+'px Arial, "Noto Sans CJK JP", sans-serif'
 g.fillText(text,x,y,max)
}
export function storeSign(idx,v){
 const key=idx+'_'+v
 if(cache.has(key))return cache.get(key)
 const w=v?144:768,h=v?696:106
 const el=screen(w,h),g=el.getContext('2d')
 const [jp,en,bg,ink]=merchants[idx%merchants.length]
 g.fillStyle=bg;g.fillRect(0,0,w,h)
 g.strokeStyle='#040c214d';g.lineWidth=6;g.strokeRect(2,2,w-4,h-4)
 if(v){
  const t=jp.replace(' ','')
  g.fillStyle=ink;g.fillRect(9,8,126,93)
  label(g,t[0],72,54,70,bg)
  for(let j=0;j<t.length;j++)label(g,t[j],72,113+510*(j+.5)/t.length,Math.min(100,475/t.length),ink,900)
  label(g,'2F',72,654,41,ink)
 }else{
  label(g,jp.split('').join(' '),306,52,73,ink,800,486)
  label(g,en,626,56,31,ink,600,192)
  g.fillStyle=ink;g.fillRect(16,15,9,76);g.fillRect(32,15,4,76)
 }
 g.fillStyle=gradient(g,0,h,'#00000036','#fff1','#0000');g.fillRect(0,0,w,h)
 cache.set(key,el);return el
}
const directions=[
 ['上野','Ueno','大手町','Otemachi','浅草','Asakusa'],
 ['浅草','Asakusa','上野','Ueno','日本橋','Nihombashi'],
 ['銀座','Ginza','浅草','Asakusa','東京駅','Tokyo Sta.'],
 ['新宿','Shinjuku','銀座','Ginza','上野','Ueno']
]
const blocks=[['日本橋北詰','Nihombashi-k.'],['室町三丁目','Muromachi 3'],['今川橋','Imagawabashi'],['神田駅前','Kanda Sta.']]
export function roadSign({type,variant}){
 const key=type+variant
 if(cache.has(key))return cache.get(key)
 const [w,h]=type==='limit'?[192,448]:type==='guide'?[1024,400]:[500,132]
 const el=screen(w,h),g=el.getContext('2d')
 const circle=(x,y,r,c)=>{g.beginPath();g.arc(x,y,r,0,2*Math.PI);g.fillStyle=c;g.fill()}
 if(type==='limit'){
  for(const y of [96,352]){
   circle(96,y,96,'#aaaeb3');circle(96,y,92,'#e6e5de');circle(96,y,89,'#c5232a');circle(96,y,71,y===96?'#faf9eb':'#144899')
  }
  label(g,'50',96,101,104,'#003479',900,135)
  g.strokeStyle='#c5232a';g.lineWidth=18;g.beginPath();g.moveTo(45,299);g.lineTo(146,403);g.stroke()
 }else if(type==='block'){
  g.fillStyle='#eaece7';g.fillRect(0,0,w,h);g.strokeStyle='#8496ad';g.lineWidth=6;g.strokeRect(0,0,w,h)
  label(g,blocks[variant][0],250,44,69,'#164377',800)
  label(g,blocks[variant][1],250,104,36,'#164377')
 }else{
  g.fillStyle='#075199';g.fillRect(0,0,w,h)
  g.strokeStyle='#e3e8e8';g.lineWidth=7;g.strokeRect(10,10,w-20,h-20)
  const [forward,eng,left,le,right,re]=directions[variant]
  const white='#f1f5f2'
  for(const [a,b,x,y] of [[forward,eng,512,65],[left,le,182,172],[right,re,842,172]]){
   label(g,a.split('').join(' '),x,y,68,white,700,300)
   label(g,b,x,y+58,42,white,500,290)
  }
  g.fillStyle=white;g.fillRect(499,173,26,195);g.fillRect(160,278,704,23)
  for(const [x,y,a] of [[512,140,0],[120,290,-1.57],[904,290,1.57]]){
   g.save();g.translate(x,y);g.rotate(a);g.beginPath();g.moveTo(0,0);g.lineTo(49,66);g.lineTo(0,45);g.lineTo(-49,66);g.fill();g.restore()
  }
  g.beginPath();g.moveTo(360,170);g.quadraticCurveTo(419,150,470,170);g.quadraticCurveTo(415,315,360,170);g.fillStyle='#1188c7';g.stroke();g.fill()
  label(g,'17',415,206,46,white,800)
  label(g,'この先 40m',733,345,38,white)
 }
 cache.set(key,el);return el
}
