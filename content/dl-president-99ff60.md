---
title: 統一版 Joption 下載
hidden: true
summary: 統一版 Joption 雙賣平衡下單機安裝程式下載。
---

<p class="lead">統一版 Joption 雙賣平衡下單機，點一下就下載最新版安裝程式。</p>

<div class="dl-box" style="text-align:center;margin:24px 0 8px"><a id="dl-btn" class="btn" href="https://github.com/Joption-tw/JOption-President/releases/latest" data-repo="Joption-tw/JOption-President" style="font-size:1.25em;padding:14px 32px">⬇ 下載統一版安裝程式</a><p id="dl-ver" style="margin:10px 0 0;font-size:14px;opacity:.75">讀取最新版本中…</p></div>

<script>
(function(){var a=document.getElementById('dl-btn'),v=document.getElementById('dl-ver');if(!a)return;var repo=a.getAttribute('data-repo');fetch('https://api.github.com/repos/'+repo+'/releases/latest',{headers:{Accept:'application/vnd.github+json'}}).then(function(r){return r.ok?r.json():null}).then(function(d){var f=d&&(d.assets||[]).filter(function(x){return /_Setup_.*\.exe$/i.test(x.name)})[0];if(!f){v.textContent='按按鈕會打開下載頁，點檔名有 Setup、結尾 .exe 的檔案下載';return}a.href=f.browser_download_url;a.setAttribute('download',f.name);v.textContent='最新版 '+(d.tag_name||'')+'　檔案：'+f.name}).catch(function(){v.textContent='按按鈕會打開下載頁，點檔名有 Setup、結尾 .exe 的檔案下載'});})();
</script>

## 下載好之後

1. 瀏覽器下方或右上角會出現下載好的檔案，**點兩下**就開始安裝。
2. 瀏覽器如果提示「這個檔案不常被下載」，選**「保留」**。
3. Windows 如果跳出「Windows 已保護您的電腦」，按 **「其他資訊」→「仍要執行」**。

有問題請聯繫歐大官方客服：

[加歐大 LINE@ 官方客服](https://line.me/ti/p/MnAWXchQ7F){.btn}
