# joption-site 進度

## 這是什麼
Joption 官網（https://www.joption.com.tw）。`content/*.md` 由 `build.py` 產生網站，推到 main 會自動部署（GitHub Actions）。

## 目前狀態（2026-11-23）
- **群益安裝說明**（`content/選單/群益安裝說明.md`，隱藏頁）已換成「群益安裝包」新流程，圖片在 `content/images/群益安裝說明/`。舊版內容與舊圖只留在 git 歷史。
- `群益安裝說明_2.md` 只剩轉址，轉到 `/選單/群益安裝說明/`（之前分享過的 _2 網址仍可用）。
- 入口：「群益下載點及安裝說明」頁第 2 張圖連到群益安裝說明。
- **FAQ 新增「排程小幫手」頁**（`content/faq/排程小幫手.md`，order 475）：下載、功能表、Joption 推薦設定（05:40 重開機、08:31 開 Joption）、按鈕說明、常見問題。圖片借用 `/images/群益安裝說明/10.png、11.png`。
- 「登入失敗」FAQ 已改成「通用設定 → 更新帳密」，連到更換金鑰流程（不再叫人刪 pw.txt）。
- 群益安裝說明第 8 節有兩個按鈕：下載排程小幫手、排程小幫手完整說明（連到 FAQ）。
- **FAQ 新增「一鍵上傳 Log 報錯」**（`content/faq/上傳log報錯.md`，order 365，11/23 已公開（拿掉 hidden），UPLOAD_URL 仍空白時顯示「即將開放」）：上傳工具在 `content/tools/log上傳.html`，檔案送到歐大 Google 帳號的 Apps Script（程式碼不在這個 repo）。工具裡 `UPLOAD_URL` 還是空白，空白時頁面顯示「上傳功能準備中」。Apps Script 部署好後把 `.../exec` 網址填進 `UPLOAD_URL`，
  - 11/23 改版：拿掉版本欄（從 Log 判讀）、聯絡改填 E-mail、可貼截圖（Ctrl+V／選檔／拖曳，最多 6 張，縮到 1920）並在頁上畫紅圈；Log、截圖、描述都選填，有一樣就能送；Log 上限 100 MB（網頁端）。11/24 加「Log 瘦身」：送出前在瀏覽器用 JSZip（`content/files/jszip.min.js`，MIT）解開 .zip，每個 Log 只留最後 1.5 MB、全部最多 4 MB，轉成一個 .txt 才上傳，解決大檔送不出去；送到 Apps Script 的檔名變成 `原檔名.txt`。步驟標題的說明文字另起一行，手機不會擠成三行。送出多了 `images:[{name,type,data}]`，沒 Log 時 `file` 是空字串——**Apps Script 要能接這兩種情況**。完成畫面教使用者截圖＋報編號給歐大、加 LINE。

- 11/25 價格選項加「中間價」＝（買進價＋賣出價）÷ 2，例子 95／95，排在立刻成交價下面：13.png 表格加一列、下單價格選擇指南/01.jpg 條列和表格都加，文字在報價區及手動下單、通用設定、下單價格選擇指南（第 4 項）。修圖程式在 scratchpad price/add_mid.py（標楷體＋Times 寫新列，其他列換底色）。
- 11/24 價格名詞統一：圖片裡的「中間偏易價→更優價二檔」「中間偏難價→更優價一檔」已改（報價區及手動下單/12、13.png，下單價格選擇指南/01.jpg；12、13 也用在通用設定頁）。文字本來就是新名詞。修圖程式在 scratchpad（price/fix.py），用 mingliu 逐字重寫。

- **凱基安裝說明**（`content/選單/凱基安裝說明.md`，隱藏頁，11/24）改成「凱基安裝包」新流程（11/24 已發布），格式照群益安裝說明；圖 01～17.png 在 `content/images/凱基安裝說明/`（舊的 01～17.jpg 只留在 git 歷史）。
  下載按鈕連到雲端「凱基雙賣平衡下單機下載\凱基安裝包.exe」（id 16tMUt6Pfk5dRgPrVz8dOzoV5LtBcSWsR）。截圖來源與打馬賽克：D:\桌面\測試\凱基安裝教學截圖（安裝包原始碼在 D:\桌面\測試\packaging\kgi_setup）。
  頁面內容不可提到其他公司（群益等），排程、換授權碼步驟直接寫在本頁、不連群益頁和更換金鑰 FAQ。「凱基下載點及安裝說明」第 1 張圖還連到舊的雲端檔（1PH1aThKqdz4oeq6Ioalu4CScp-IpiVAF），要不要改成安裝包待使用者決定。
- 11/29 自我介紹頁上方媒體區（安慶大華按鈕下面、比賽與獲獎上面，歐大指定的位置）加了 2026 大會特刊專訪兩頁（第 76～77 頁，`/images/歐大的自我介紹/17.jpg、18.jpg`，原圖縮到寬 1600），圖說照去年寫「全球期貨交易者大會特刊報導」。頁面文字不寫本名（圖裡有）。
- 11/29 自我介紹頁「2026 期貨日報全球賽」段補了本金收益率 16.29%、群益期貨（香港），加三段短文（頒獎大會 11/27～28 廣州南沙、大會現場、和台灣朋友一起得獎）和照片（長邊縮到 1600，兩張一排）。原本 14 張，11/29 歐大要求拿掉重複的：去掉 25（同 28 拿獎在風采牆前）、26（同 24 攤位合照）、29（同 23 台上合照）、32（名牌＋特刊，特刊上面已有），剩 19～24、27、28、30、31 共 10 張。
- 12/1 數學第 5 題（正三角形與正方形鋪色面積）同樣做法：`content/tools/q5-lesson.html`，https://www.joption.com.tw/tools/q5-lesson.html 。歐大要求加了第 3 步（補充）：正三角形面積 (√3/4)s² 怎麼來，附小圖（畫高、畢氏定理），共 6 步。
- 11/30 數學第 12 題輔助線逐步講解（八年級，△GFH 面積）放成不公開網頁：`content/tools/q12-lesson.html`，網址 https://www.joption.com.tw/tools/q12-lesson.html 。不在選單、搜尋、sitemap，加了 noindex，只有知道網址的人看得到。原檔是歐大給的 q12-lesson.zip（單一 html，沒有外部檔案）。12/1 歐大要更清楚：改寫成 9 步（先設 GH=x 藍、FH=y 粉紅，每步一個關係式），下方「目前知道的」逐步累積，答案收在「看答案」裡，可點圓點跳步、鍵盤左右鍵。
- **12/3 各券商下載頁**（可單獨分享、看不到別家）：`content/` 根目錄的隱藏頁，網址帶隨機碼。按鈕「⬇ 下載X版安裝程式」用網頁上的小程式問 GitHub 最新版，直接下載 `*_Setup_*.exe`（讀不到才退回發行頁），下面寫下載後點兩下安裝、「保留」「仍要執行」。不連安裝說明（那是雲端硬碟的「安裝包」，不同東西）。
  - 群益 /dl-capital-14c4c7/ → JOption-Capital；凱基 /dl-kgi-322753/ → JOption-KGI；富邦 /dl-fubon-3691f1/ → JOption-Fubon；台新 /dl-taishin-67b852/ → JOption-Taishin（12/3 加）；統一 /dl-president-99ff60/ → JOption-President（12/3 加，五家齊了）
  - 「下載及安裝說明」頁歐大專用 5 個按鈕下面放「客人下載網址＋複製」。網址在原始碼裡是加密的（AES，金鑰由歐大登入的 E-mail 算出，存在那台瀏覽器 localStorage `jo-owner-k`；site.js `ownerSecrets`）。舊的登入沒有金鑰，要登出再登入一次。
  - 之後要改網址或加新的一家：先照樣做下載頁，再用 `deno run owner_secret.ts <歐大E-mail> '<JSON 全部五家網址>'` 重算 data-ct/data-iv 換進 index.md。E-mail 不要寫進 repo（repo 是公開的）。
- 12/3 群益安裝說明的 API 版本改成 2.13.58（表格和第 213 行兩處）。

## 操作手冊改版（2026-12-05 起，照新版 Joption v2026.12.4.13）
- 交接：`群益資料夾\操作手冊改版_交接.md`。歐大確認的目錄：總覽＋8 頁操作畫面 → 懶人包 → 全策略說明 → FAQ 最後整理。
- **歐大規定：手冊不提任何券商名稱、不放券商 logo，也不提美選、陸選**（文字和截圖都是；「切換商品」按鈕不介紹）。
- **第一批已上線（12/5）**：`content/選單/操作手冊/`（index children:false、order 70）＋第一次開啟與登入 10、主畫面總覽 20、報價表與手動下單 30、下單回報庫存與log 40（檔名小寫 log，網址分大小寫）、策略視窗怎麼用 50、系統設定 60、版面與排版 70、更新版本與一鍵報錯 80。圖在 `content/images/操作手冊/`。
- 舊頁 介面說明／訊息區說明／報價區及手動下單／通用設定 改成 hidden 轉址頁；首頁卡片（site.toml）改連 /選單/操作手冊/；全策略說明各頁「價格說明」連到 /選單/操作手冊/報價表與手動下單/#價位別。舊圖資料夾先留著（FAQ telegram 還在用 通用設定/07、08）。
- 標題錨點用 `## 標題 {#id}`（markdown 沒有自動 id）。
- **截圖做法**：雲端 `JOption下單機_安裝版\JOption_<版>.zip` 解到 scratchpad（不要碰 C:\JOption 正在用的那份），`JOption.exe --snapshot 檔.png --size 1920x1040 [--tab 下單回報|庫存|Log|手工單|策略顯示|滑價|模擬帳戶|排版|策略名] [--layout A|B|C|Legacy] [--demo-orders]`；系統設定、登入、版本更新、一鍵報錯要用 UI Automation＋PostMessage 點開再 PrintWindow（PowerShell 5.1 腳本要存 UTF-8 BOM）。登入圖要遮期貨商那格和標題小圖示；系統設定「紀錄」頁要遮 CapitalLog 那行；版本清單有兩行寫到券商要遮。
- 內容來源：原始碼 `src\JOption.App\Ui\StrategyHelp.cs`（每個策略說明）、`ControlHelp.cs`、`Forms\SettingsForm.cs`——就是程式裡滑鼠停 5 秒的說明。
- **第二批已上線（12/5，commit 95d9cbb）**：懶人包（前半觀念保留，#執行、#進階設定、#參數 改新版）＋全策略說明 index（children:false、order 130，分六類）＋16 頁，固定格式「lead→視窗圖→它怎麼做→怎麼啟動→參數①②…→設定範例（以下只是示範）→注意」，範本是雙賣建倉.md。新檔：加減碼策略3 178、Delta平衡法 185、Delta平衡 200、試算 205、Delta權重設置 207；put點數控管 轉址到 call點數控管（#put）；減碼策略 order 220→175；指定清倉 240、閃電清倉 250（對調）。策略圖在 `content/images/策略/`（`--snapshot --tab 策略名`，懶人包 `--section 1` 是參數頁）。
- 寫法依據：StrategyHelp＋`[ParamField]`（`scratchpad\params\*.txt`）＋策略原始碼；說明跟程式不一致時照程式寫。
- **程式和說明對不上、要開發者決定的（網頁已照程式寫）**：C/P Delta平衡法視窗①小字方向寫反（網頁有提醒句，改程式後要刪）；減碼策略「保證金上限」預設 0 = 永遠不下單；加碼策略2 參數提示 C 值公式寫 ÷B（程式是 ÷A）；點數試算「抓取外部資料」沒接上；試算「剩餘倒數」固定 0:00；保證金回收2「不下總量低於」沒作用；指定／閃電清倉、雙買建倉檔位預設值方向反了（抓不到部位）；加(減)碼策略3 預設夜盤不加倉。
- 自編範例要歐大看：Delta平衡法、Call/Put Delta平衡、Delta權重設置的數字。
- **下一步**：第三批 FAQ（如何更新程式、更換金鑰流程、快速生成 Log、Telegram、如何分享績效都是舊版畫面）。安裝說明要不要改版、「切換商品」按鈕要不要遮，還沒問歐大。

## 重要做法
- 下載檔放 `content/files/`（原樣複製，網址 `/files/檔名`）；`content/tools/` 只能放 html。
- 排程小幫手改版時：換 `content/files/` 裡的安裝檔，並改兩個地方的連結版本號（群益安裝說明第 8 節、FAQ 排程小幫手頁）。
- 部署：`.github/workflows/deploy.yml` 已拆成 build／deploy 兩個工作、Pages 元件用 v5（11/24 同一工作裡 deploy-pages 連續找不到剛上傳的 github-pages 產物，拆開才好）。不要改回同一個工作；重跑請推新 commit，不要 re-run（會出現兩份產物）。
- 轉址用 front matter `redirect: /路徑/`。
- 側邊選單最下面的外部連結都是 `content/` 根目錄的轉址頁（只有 title／order／redirect）：歐大選擇權教室 900、富台指轉換器 910、歷史時間價值比對 920（sample/time-value）、示範帳號投資報表 930（Investment-Report demo）、同學會監控中心 940（/tools/monitor.html，11/24 起放進選單）。要加新的照這樣做一個 .md。
- 不想在頁面下方列出「本單元內容」子頁卡片：front matter 加 `children: false`（側邊選單照樣有子頁）。11/24 用在「下載及安裝說明」，該頁只寫「請聯繫歐大官方客服」＋加 LINE@ 按鈕。
- **歐大專用頁**：front matter `owner: true`（通常配 `hidden: true`）→ 一般人只看到「請聯繫歐大官方客服」＋LINE@ 按鈕和小小的「歐大登入」；輸入歐大 E-mail（網站只存雜湊）後存在瀏覽器，才顯示內容。11/24 群益／凱基下載點和新增的台新、富邦期貨、統一期貨（後三頁目前只寫「準備中」，等歐大給下載點和圖）改成這樣；元富頁改成轉址到台新、元富圖已刪，入口在「下載及安裝說明」頁的「歐大專用」按鈕。11/25 加「每週換週自動化說明」（同資料夾，order 320，歐大要求公開：不是 owner 頁、在選單裡，入口按鈕放在 LINE@ 按鈕旁），內容是 9 張簡報圖 `content/images/每週換週自動化說明/01～09.jpg`，原稿是 Artifact 簡報 https://claude.ai/artifact/H9mx6514gNiyUzsze9QsZC 。注意這是藏起來不是加密，知道網址的人看原始碼還是看得到；hidden 頁另加 noindex。
- 部署確認：查 GitHub Actions 最新 run 的 head_sha 完成，再 curl 正式網址看新文字。

## 試過失敗的
- 把 exe 放 `content/tools/` → build.py 當文字讀，UnicodeDecodeError。
- 電腦螢幕鎖住時截程式畫面會全黑；改用 PIL 修舊圖數字。

## 下一步 / 待決定
- 排程小幫手截圖的 08:31 是修圖的，螢幕開著時可以重截。
