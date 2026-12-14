// Pixel counts are for the drawing buffer. CSS and the chase camera always
// follow the viewport, including when a portrait device rotates.
const presets = [
 {id:'auto', title:'自動', tag:'動態', hint:'依幀率調整解析度，目標為 60 FPS。'},
 {id:'performance', title:'效能', tag:'720p', height:720, hint:'縮短遠景距離，降低繪圖負載。'},
 {id:'balanced', title:'平衡', tag:'1080p', height:1080, hint:'保留街景與路面細節，適合日常駕駛。'},
 {id:'ultra', title:'極致', tag:'1440p', height:1440, hint:'延長精細模型的顯示距離，提升路牌與店面清晰度。'},
 {id:'cinema', title:'電影級', tag:'4K', height:2160, hint:'最高精度路面與遠景。顯示卡負載高，適合觀景。'}
]
const presetFor = id => presets.find(p=>p.id===id) || presets[0]
function settings(id,w,h,dpr,light,scale=1){
 const preset=presetFor(id)
 const long=Math.max(w,h), short=Math.min(w,h)
 // Keep the full field of view without exceeding the budget on ultrawide screens.
 const fit=y=>Math.min(y/short,Math.round(y*16/9)/long)
 const ratio=preset.height?fit(preset.height):Math.min(dpr,fit(light?810:1080))*scale
 const width=Math.max(1,Math.round(w*ratio)),height=Math.max(1,Math.round(h*ratio))
 const level=preset.height?presets.indexOf(preset)-1:scale<.9?0:scale>1.14?2:1
 return {width,height,level}
}
function adaptiveScale(){
 let scale=1,stable=0,cooldown=0
 return {
  get value(){return scale},
  // Each sample covers 1.4 s. Require sustained headroom and give a recent
  // downshift time to settle before another attempt at higher resolution.
  sample(fps,light){
   if(cooldown)cooldown--
   if(fps<46){
    stable=0
    cooldown=4
    scale=Math.max(.55,scale-(fps<29?.2:.1))
   }else if(fps>=56&&!cooldown){
    if(++stable>=3){scale=Math.min(light?1:4/3,scale+.08);stable=0}
   }else stable=0
   return scale
  }
 }
}
module.exports={presets,presetFor,settings,adaptiveScale}
