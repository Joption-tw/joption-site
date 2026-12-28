(function () {
  // 手機與首頁的抽屜選單
  var btn = document.querySelector('.menu-btn');
  var scrim = document.querySelector('.scrim');
  function setNav(open) {
    document.body.classList.toggle('nav-open', open);
    scrim.hidden = !open;
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
  }
  document.querySelector('.sidebar').addEventListener('click', function (e) {
    if (e.target.closest('a')) setNav(false);
  });
  btn.addEventListener('click', function () { setNav(!document.body.classList.contains('nav-open')); });
  scrim.addEventListener('click', function () { setNav(false); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') setNav(false); });
  // 只捲選單本身，不要動到頁面的捲動位置
  var current = document.querySelector('.sidebar [aria-current]');
  if (current) {
    var side = document.querySelector('.sidebar');
    side.scrollTop = current.getBoundingClientRect().top - side.getBoundingClientRect().top - side.clientHeight / 2;
  }

  // 點圖放大：手機上用原始大小顯示，可以左右滑動或兩指縮放
  var zoom = document.getElementById('zoom');
  var zoomImg = zoom.querySelector('img');
  document.querySelector('.prose') && document.querySelector('.prose').addEventListener('click', function (e) {
    var img = e.target;
    if (img.tagName !== 'IMG' || img.closest('a')) return;
    zoomImg.src = img.dataset.full || img.currentSrc || img.src;
    zoom.showModal();
    zoom.scrollTo(0, 0);
  });
  zoom.addEventListener('click', function () {
    zoom.close();
    zoomImg.removeAttribute('src');
  });

  // 內嵌工具的高度跟著內容走
  document.querySelectorAll('iframe.tool').forEach(function (frame) {
    function fit() {
      try {
        var doc = frame.contentDocument;
        if (!doc || !doc.documentElement) return;
        if (!doc.body) return;
        // 量內容實際到哪裡，不用 scrollHeight：它至少是框的高度，框只會變大不會縮
        var body = doc.body, view = doc.defaultView;
        var h = Math.ceil(body.getBoundingClientRect().bottom + (parseFloat(view.getComputedStyle(body).marginBottom) || 0) + view.scrollY);
        if (h > 100 && Math.abs(h - frame.offsetHeight) > 1) frame.style.height = h + 'px';
      } catch (e) {}
    }
    frame.addEventListener('load', function () {
      fit();
      frame.parentNode.classList.add('ready');
      try {
        // 要用框裡面那一頁自己的 ResizeObserver，外面這頁的看不到框裡的尺寸變化
        new frame.contentWindow.ResizeObserver(fit).observe(frame.contentDocument.body);
      } catch (e) {}
      // 保險：報價、字型晚到時內容會變高，每秒再量一次（沒變就不動）
      setInterval(fit, 1000);
    });
  });

  // 互動績效網頁：照它手機版的做法，用 1040 寬排好再縮到框的寬度，版面才不會擠
  document.querySelectorAll('.report-box').forEach(function (box) {
    var frame = box.querySelector('iframe');
    function fit() {
      var w = box.clientWidth, scale = Math.min(w / 1040, 1); // 框夠寬就照原尺寸，不放大
      var h = Math.min(screen.width, screen.height) < 600 ? 1800 : 1000; // 手機上兩頁排成一整頁，比較高
      frame.style.width = w / scale + 'px';
      frame.style.height = h + 'px';
      frame.style.transform = 'scale(' + scale + ')';
      box.style.height = h * scale + 'px';
    }
    fit();
    window.addEventListener('resize', fit);
  });

  // 分享：網址用正式網址（canonical），手機叫出系統分享選單，不支援的就複製連結
  var bar = document.querySelector('.share');
  if (bar) {
    var link = document.querySelector('link[rel=canonical]');
    var url = link ? link.href : location.href.split('#')[0];
    var title = document.title;
    var done = bar.querySelector('.share-done');
    bar.querySelector('[data-line]').href = 'https://social-plugins.line.me/lineit/share?url=' + encodeURIComponent(url);
    function copy() {
      function ok() { done.textContent = '已複製連結'; setTimeout(function () { done.textContent = ''; }, 2500); }
      if (navigator.clipboard) navigator.clipboard.writeText(url).then(ok, function () { prompt('複製這個連結', url); });
      else prompt('複製這個連結', url);
    }
    bar.querySelector('[data-copy]').addEventListener('click', copy);
    bar.querySelector('[data-share]').addEventListener('click', function () {
      if (navigator.share) navigator.share({ title: title, url: url }).catch(function () {});
      else copy();
    });
  }

  // 全站搜尋：逐字比對，中文不需要斷詞
  var input = document.getElementById('q');
  var box = document.getElementById('results');
  var data = null;
  function load() {
    if (data) return Promise.resolve(data);
    return fetch((document.documentElement.dataset.base || '') + '/search.json').then(function (r) { return r.json(); }).then(function (d) { data = d; return d; });
  }
  function clean(s) {
    var div = document.createElement('div');
    div.textContent = s;
    return div.innerHTML;
  }
  function run() {
    var words = input.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    if (!words.length) { box.hidden = true; return; }
    load().then(function (pages) {
      var hits = pages.map(function (p) {
        var title = p.t.toLowerCase(), text = p.x.toLowerCase(), score = 0;
        for (var i = 0; i < words.length; i++) {
          var inTitle = title.indexOf(words[i]) >= 0, inText = text.indexOf(words[i]) >= 0;
          if (!inTitle && !inText) return null;
          score += inTitle ? 10 : 1;
        }
        return { p: p, score: score, at: text.indexOf(words[0]) };
      }).filter(Boolean).sort(function (a, b) { return b.score - a.score; }).slice(0, 12);
      if (!hits.length) { box.innerHTML = '<p>找不到相關內容，換個關鍵字試試。</p>'; box.hidden = false; return; }
      box.innerHTML = hits.map(function (h) {
        var snippet = h.at >= 0 ? h.p.x.slice(Math.max(0, h.at - 20), h.at + 50) : '';
        var safe = clean(snippet);
        words.forEach(function (w) {
          var re = new RegExp(clean(w).replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'gi');
          safe = safe.replace(re, function (m) { return '<mark>' + m + '</mark>'; });
        });
        return '<a href="' + encodeURI(h.p.u) + '"><b>' + clean(h.p.t) + '</b>' + (safe ? '<small>' + safe + '</small>' : '') + '</a>';
      }).join('');
      box.hidden = false;
    });
  }
  input.addEventListener('input', run);
  input.addEventListener('focus', function () { load(); if (input.value.trim()) run(); });
  document.addEventListener('click', function (e) { if (!e.target.closest('.search')) box.hidden = true; });
  input.addEventListener('keydown', function (e) {
    if (e.key === 'Enter') { var first = box.querySelector('a'); if (first) location.href = first.href; }
    if (e.key === 'Escape') { box.hidden = true; input.blur(); }
  });
})();

// 訪客人數：每一頁都回報（一個瀏覽器一天算一次），首頁才顯示。網址在 site.toml 的 counter_url。
(function () {
  var url = document.documentElement.dataset.counter;
  if (!url) return;
  var box = document.querySelector('.visits');
  var id = '', hit = true;
  var today = new Date().toLocaleDateString('sv', { timeZone: 'Asia/Taipei' });
  try {
    id = localStorage.getItem('jo-visitor') || '';
    if (!id) {
      id = Math.random().toString(36).slice(2, 14);
      localStorage.setItem('jo-visitor', id);
    }
    hit = localStorage.getItem('jo-day') !== today;
  } catch (e) {}
  if (!id) id = Math.random().toString(36).slice(2, 14);
  function show(d) {
    if (!box || typeof d.total !== 'number') return;
    ['today', 'online', 'total'].forEach(function (k) {
      box.querySelector('[data-k="' + k + '"]').textContent = Number(d[k]).toLocaleString('zh-TW');
    });
    box.hidden = false;
  }
  function ping(count) {
    return fetch(url + '?id=' + id + (count ? '&hit=1' : ''))
      .then(function (r) { return r.json(); })
      .then(function (d) {
        if (count) try { localStorage.setItem('jo-day', today); } catch (e) {}
        show(d);
      })
      .catch(function () {});
  }
  ping(hit);
  // 開著網站時每 2 分鐘報到一次，在線人數才準
  setInterval(function () { if (document.visibilityState === 'visible') ping(false); }, 120000);
})();

(function () {
  // 歐大專用頁：E-mail 對了才顯示（存的是 E-mail 的雜湊，不是 E-mail 本身）
  // 注意：網站是公開的靜態檔，這只是把頁面藏起來，不是加密
  var OWNER = '88ac55c6c6af6463c0ce815db2c05da18c97449ffc26af6d65aae9faaf3159ee';
  var KEY = 'jo-owner';
  var LINE = 'https://line.me/ti/p/MnAWXchQ7F';
  function saved() { try { return localStorage.getItem(KEY) === OWNER; } catch (e) { return false; } }
  function sha(text) {
    return crypto.subtle.digest('SHA-256', new TextEncoder().encode(text)).then(function (b) {
      return Array.prototype.map.call(new Uint8Array(b), function (x) { return ('0' + x.toString(16)).slice(-2); }).join('');
    });
  }
  function loginBox(box) {
    box.innerHTML = '<details class="owner-box"><summary>歐大登入</summary>' +
      '<form><input type="email" placeholder="E-mail" autocomplete="email" required> <button class="btn" type="submit">登入</button>' +
      '<span class="owner-msg" role="alert"></span></form></details>';
    box.querySelector('form').addEventListener('submit', function (e) {
      e.preventDefault();
      var v = box.querySelector('input').value.trim().toLowerCase();
      sha(v).then(function (h) {
        if (h !== OWNER) { box.querySelector('.owner-msg').textContent = '這個 E-mail 沒有權限'; return; }
        try { localStorage.setItem(KEY, h); } catch (err) {}
        ownerKey(v).then(function (k) { try { localStorage.setItem(KEY + '-k', k); } catch (err) {} })
          .catch(function () {}).then(function () { location.reload(); });
      });
    });
  }
  function logoutBox(box) {
    box.innerHTML = '<button class="owner-out" type="button">歐大登出</button>';
    box.firstChild.addEventListener('click', function () { try { localStorage.removeItem(KEY); localStorage.removeItem(KEY + '-k'); } catch (e) {} location.reload(); });
  }
  // 只給歐大看的資料（例如各家客人下載網址）在原始碼裡是加密的：用登入的 E-mail 算出金鑰才解得開（加密工具 owner_secret.ts）
  var enc = new TextEncoder();
  function b64(s) { return Uint8Array.from(atob(s), function (c) { return c.charCodeAt(0); }); }
  function ownerKey(email) {
    return crypto.subtle.importKey('raw', enc.encode(email), 'PBKDF2', false, ['deriveBits']).then(function (base) {
      return crypto.subtle.deriveBits({ name: 'PBKDF2', salt: enc.encode('joption-owner-v1'), iterations: 150000, hash: 'SHA-256' }, base, 256);
    }).then(function (bits) { return btoa(String.fromCharCode.apply(null, new Uint8Array(bits))); });
  }
  // 歐大專區的下載鈕：從客人下載頁讀出放安裝檔的地方，直接連到最新版；讀不到就先連到客人下載頁
  function dlButton(btn, url) {
    if (!url) { btn.textContent = btn.textContent.replace('⬇ 立即下載', '') + '：準備中'; return Promise.resolve('下載點準備中'); }
    btn.href = url;
    return fetch(new URL(url).pathname).then(function (r) { return r.text(); }).then(function (html) {
      var a = new DOMParser().parseFromString(html, 'text/html').getElementById('dl-btn');
      return fetch('https://api.github.com/repos/' + a.dataset.repo + '/releases/latest').then(function (r) { return r.json(); });
    }).then(function (d) {
      var f = d.assets.filter(function (x) { return /_Setup_.*\.exe$/i.test(x.name); })[0];
      btn.href = f.browser_download_url;
      btn.title = f.name;
      return '最新版 ' + d.tag_name;
    }).catch(function () { return '按下去會打開下載頁'; });
  }
  function ownerSecrets() {
    var boxes = document.querySelectorAll('[data-owner-secret]');
    if (!boxes.length) return;
    var k = null;
    try { k = localStorage.getItem(KEY + '-k'); } catch (e) {}
    boxes.forEach(function (box) {
      var slots = box.querySelectorAll('[data-dl]');
      var btns = box.querySelectorAll('[data-dl-btn]'), note = box.querySelector('[data-dl-note]');
      function say(text) { if (note) note.textContent = text; }
      if (!k) { say('按最下面「歐大登出」再登入一次，下載鈕就能按'); slots.forEach(function (s) { s.textContent = '按下面「歐大登出」再登入一次，客人下載網址就會出現'; }); return; }
      crypto.subtle.importKey('raw', b64(k), 'AES-GCM', false, ['decrypt']).then(function (key) {
        return crypto.subtle.decrypt({ name: 'AES-GCM', iv: b64(box.dataset.iv) }, key, b64(box.dataset.ct));
      }).then(function (buf) {
        var map = JSON.parse(new TextDecoder().decode(buf));
        if (btns.length) Promise.all(Array.prototype.map.call(btns, function (b) { return dlButton(b, map[b.dataset.dlBtn]); }))
          .then(function (v) { say(btns.length > 1 ? '按下去直接下載各家最新版' : v[0]); });
        slots.forEach(function (s) {
          var url = map[s.dataset.dl];
          if (!url) { s.textContent = '客人下載網址：準備中'; return; }
          s.innerHTML = '<a class="btn dl-new" href="' + url + '" target="_blank" rel="noopener"></a> <button type="button" class="dl-copy">複製</button><div class="dl-url"></div>';
          s.querySelector('a').textContent = '⬇ ' + (s.dataset.dlName || '') + '客人下載網頁(新版)';
          s.querySelector('.dl-url').textContent = url;
          s.querySelector('button').addEventListener('click', function (ev) {
            var b = ev.currentTarget;
            navigator.clipboard.writeText(url).then(function () { b.textContent = '已複製'; setTimeout(function () { b.textContent = '複製'; }, 1500); });
          });
        });
      }).catch(function () { say('解不開：請按最下面「歐大登出」再登入一次'); slots.forEach(function (s) { s.textContent = '解不開：請按「歐大登出」再登入一次'; }); });
    });
  }
  var ok = saved();
  if (document.body.classList.contains('owner-only') && !ok) {
    var art = document.querySelector('main .prose');
    var h1 = art && art.querySelector('h1');
    if (art) {
      art.innerHTML = '';
      if (h1) art.appendChild(h1);
      art.insertAdjacentHTML('beforeend', '<p>請聯繫歐大官方客服</p><p><a class="btn" href="' + LINE + '" rel="noopener">加歐大 LINE@ 官方客服</a></p><div class="owner-login"></div>');
    }
  }
  if (ok) { document.querySelectorAll('.owner-links').forEach(function (el) { el.hidden = false; }); ownerSecrets(); }
  document.querySelectorAll('.owner-login').forEach(function (box) { (ok ? logoutBox : loginBox)(box); });
  document.body.classList.add('owner-ready');
})();
