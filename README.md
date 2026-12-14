# KAIRO 海路 2.2　｜　東京街景與乾燥路面

![KAIRO 海路東京街景，WebGPU 遊戲畫面](Kairo-Tokyo.jpg)

[4K 畫面](Kairo-Tokyo-4K.png) · [輕量模式](Kairo-Tokyo-Lite.png) · [Blender 街景](Kairo-Tokyo.blend) · [測試紀錄](TESTS.md)

預設場景是東京日本橋一帶的午後街道。玩家可以沿雙向四線道自由漫遊，或在七個檢查點間與對手競速。按 Q 開啟暫停選單，使用「街景」按鈕切換到龍川的黃昏、機械龍與瀑布，保留車輛位置和賽事進度。兩種街景與所有畫質均使用乾燥柏油。

街道是原創的 8 × 8 街廓，沒有重建真實導航路線。參考 GO TOKYO 的[日本橋](https://www.gotokyo.org/en/destinations/central-tokyo/nihombashi/index.html)與[秋葉原](https://www.gotokyo.org/en/destinations/central-tokyo/akihabara/index.html)街景，設計石材立面、玻璃辦公樓、外露梯間、商店招牌和路口。所有建模、標誌和天空均自行製作。晴空塔等遠方地標位於程序產生的天際線。

## 快速開始

[直接在瀏覽器遊玩](https://ethanchang1118.github.io/kairo-tokyo/) · [開啟最新單檔版](https://ethanchang1118.github.io/kairo-tokyo/Kairo.html)

下載 [Kairo.html](Kairo.html) 後，用桌面版 Chrome 或 Edge 開啟檔案，等街景出現後按住 W 或 ↑。遊戲自動從自由漫遊開始。音效在第一次操作後啟用。勿用文件閱讀器的靜態預覽遊玩。

如果本機瀏覽器限制開啟 HTML，可在解壓縮後的專案目錄執行下方命令，再前往 http://localhost:3000 。預先建置的版本無需下載任何模型、地圖、圖片或聲音。

    python3 -m http.server 3000 --directory public

| 按鍵 | 功能 |
| --- | --- |
| W / ↑ | 按住加速 |
| S / ↓ | 煞車，停下後繼續按住即可倒車 |
| A、D / ←、→ | 向左或向右轉 |
| 空白鍵配合轉向 | 時速超過約 22 km/h 時使用手煞車甩尾 |
| F 或右上角 ↻ | 回到附近有空間的車道，保留賽事進度 |
| R | 前往起跑線開始龍川衝刺，再按一次可退出 |
| C | 切換遠近追蹤視角 |
| T | 晴朗、多雲、陰天依序切換，天氣也會每 65 秒自動變化 |
| Q、Esc 或右上角「畫質」 | 暫停並選畫質、檢視實際繪圖尺寸與最近幀率、切換 3D／輕量、控制音效及賽事 |

觸控裝置可同時按住油門和方向鍵。起跑前倒數三秒，倒數期間可以先按住油門。跟隨小地圖的螢光路線，進入檢查點中心 13 公尺內即可通過。最後一段會回到第一個路口。轉彎前先煞車，注意橫向來車。被撞停時可以倒車或低速轉向離開。玩家不受紅燈限制，市區車輛會遵循號誌。

## 選擇畫質

按 **Q** 或點右上角「畫質」，可在相同機位預覽，按「繼續駕駛」或 Q 返回。面板顯示渲染模式、實際繪圖尺寸與最近一次行駛的平均 FPS。切換後要先繼續遊戲約 1.4 秒，才有新的幀率讀值。

| 選項 | 16∶9 的繪圖尺寸 | 適用情況 |
| --- | --- | --- |
| 自動 | 隨幀率調整 | 預設選項。建議先用此模式駕駛 |
| 效能 | 1280 × 720 | 減少遠景和繪圖負載 |
| 平衡 | 1920 × 1080 | 日常駕駛 |
| 極致 | 2560 × 1440 | 細看建築與車身 |
| 電影級 | 3840 × 2160 | 高負載，適合觀景或擷取畫面 |

四種手動設定會固定畫質。其他長寬比等比例放入所選範圍，直向螢幕則將寬高對調。高於螢幕像素的畫面會縮小顯示。自動模式每約 1.4 秒測量一次，平均低於 46 FPS 時降低負載，冷卻後連續三次達到 56 FPS 即逐步回升。切換畫質不會重設車輛位置或賽事進度。

瀏覽器允許本機儲存時會記住上次選擇的畫質。若設定過高造成卡頓，可在網址尾端加上 `#auto` 後重新載入，略過已保存的設定。渲染模式每次啟動都會依硬體偵測重新選擇。

## 顯示與效能

- **3D** 使用 Three.js WebGPURenderer，支援 WebGPU 與 WebGL 2。移除反射攝影機與積水貼圖，改用城市輪廓產生一次性的建築投影，疊加路面顆粒、修補接縫、輪胎磨痕與排水溝。車漆及玻璃使用程序生成的街景近似環境光。行人共用可重複使用的骨架，只有鄰近視野內的角色佔用繪圖物件。
- **輕量** 使用 Canvas 2D 重新投影同一批 Blender 模型的預先渲染視圖，共用車輛物理、車流、計時和 AI。街景直接繪製在主畫布，移除過去為倒影準備的全尺寸中介畫布。側面透視、遮擋和陰影較簡化。軟體繪圖或缺少硬體加速的裝置預設使用此模式。
- 兩種渲染模式都支援自動及四種固定畫質。暫停選單可直接切換模式。也可以在網址末尾加上 `#lite`、`#gpu` 或 `#webgl` 指定啟動模式。完整 3D 建議使用支援硬體加速與 DecompressionStream 的新式瀏覽器。
- 控制與碰撞的模擬子步最長 1/120 秒。遊戲以街機操控為主，車輪彈簧、側滑和加減速採用簡化物理。雲層使用程序全景，水霧使用粒子，沒有逐幀光線追蹤、完整體積散射或車體形變。展示的畫面與效能依裝置而異。

## 原始模型與重建

**Kairo-Tokyo.blend** 是方便檢視東京模型的獨立街景，實際遊戲透過 tokyo.js 和 world.js 排列資產。十組原始 Blender 檔和同名生成腳本在 assets 目錄。

| 來源 | 內容 |
| --- | --- |
| tokyo | 石材辦公樓、帶陽台的集合住宅、雙店面商業樓 |
| pedestrians | 西裝通勤族與背包行人，含獨立雙腿 |
| commuter | 黑色計程車與白色廂型車 |
| vehicles | K-86 跑車、輪組、市區轎車 |
| architecture | 商場、霓虹塔、路燈、販賣機 |
| district | 日式旅館、生態塔 |
| nature | 櫸樹、五瓣櫻花、垂藤、花叢、岩峰 |
| actors | 撐傘行人、服務機器人、鹿、白鷺與活動關節 |
| dragon | 分節機械龍 |
| rail | 單軌列車、橋墩、軌道 |

遊戲模型與烘焙視圖已內嵌於 assets/models.js 和 assets/images.js。標誌與日文招牌使用作業系統字型。Three.js 授權見 THREE-LICENSE.txt。

1. 使用 Node.js 22 以上執行 `npm ci`、`npm test` 及 `npm run build`。建置會讓根目錄與 public 的入口和腳本一致，並輸出可獨立使用的 HTML。
2. 若要修改網格，在 Blender 4.3 編輯 assets 內的模型，保留物件命名前綴與 origin 屬性。用 Linux、Blender、g++、Python 3、NumPy 及 Pillow 執行 `bash bake.sh` 後再建置。export.py 用 Blender 的 BVH 做局部遮蔽烘焙。bake.py 與 raster.cpp 負責產生相容模式使用的視圖。
3. 如需完全從腳本產生十份 Blender 來源，可在備份手動修改後執行 `bash bake.sh --model`，這會重寫對應的 .blend。使用 `blender -b -P assets/tokyo_showcase.py` 可重建東京展示場景。

## 發布至 GitHub Pages

推送或合併到 `main` 時，[GitHub Actions](https://github.com/EthanChang1118/kairo-tokyo/actions/workflows/pages.yml) 會用 Node.js 24 執行 `npm ci`、`npm test` 和 `npm run build`。測試或建置失敗時，網站會保留原版。若有修改 Blender 模型，請先烘焙並一併提交更新後的 `assets/models.js` 和 `assets/images.js`。

網站從 `gh-pages` 的根目錄發布。工作流程只更新遊戲首頁、程式、單檔版及授權文字。它會比對線上首頁和程式是否與建置結果一致。要重新發布，請在上方 Actions 連結選擇 **Run workflow**，使用 `main` 分支。已開啟的遊戲重新整理後即可載入新版。

## 驗證

- `npm test` 執行畫質、物理和車流測試，包含迎面碰撞、後車追撞、側擦、被擠到路緣、轉向脫困、倒車、號誌、排隊與 AI 完賽。
- 選用測試需要 Playwright、Linux 上的 /usr/bin/chromium 和執行中的本機伺服器。使用 `node test.cjs drive offline` 測試斷網後的本機單檔、`node quality.browser.cjs` 驗證設定及暫停預覽、`node test.cjs drive html` 測試單檔操作，`node test.cjs phone html` 檢查手機尺寸，`node regression.cjs` 重現碰撞和旋轉畫面。測試專用的車輛起始位置不會寫入遊戲版本。
- `node pace.cjs` 統計按住油門時的動畫幀間隔。`node gpu.test.cjs 2160` 使用軟體 WebGPU 將 3D 場景渲染至 3840 × 2160 離屏紋理，讀回影像並存為 `/tmp/webgpu.png`。可將高度換成 720、1080 或 1440，並用 `--cycle` 檢查同一個場景切換設定後的渲染。這項測試驗證繪圖結果，無法證明實體顯示卡的即時幀率。

- 使用 `node dry.test.cjs` 驗證晴天、多雲、陰天、兩種街景、競賽及乾燥路面。以 `node dry.bench.cjs` 驗證固定 720p 直線行駛。若保有 2.1 版的舊 HTML，可將該檔路徑作為參數，交替比較兩個版本的幀率。
