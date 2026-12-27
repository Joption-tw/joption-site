"""把 content/ 裡的 Markdown 組成整個網站，輸出到 dist/。

    python build.py            產生網站
    python build.py --serve    開本機預覽（輸出到 .preview/），存檔後自動更新，也可以拖曳調整選單順序
"""
import concurrent.futures, hashlib, html, http.server, json, os, re, shutil, sys, threading, time, tomllib, urllib.parse, webbrowser

import markdown
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(ROOT, "content")
THEME = os.path.join(ROOT, "theme")
DIST = os.path.join(ROOT, "dist")
PREVIEW = os.path.join(ROOT, ".preview")
ADMIN_JS = os.path.join(ROOT, "admin", "order.js")
SORTABLE_URL = "https://cdnjs.cloudflare.com/ajax/libs/Sortable/1.15.2/Sortable.min.js"
BUILD_LOCK = threading.Lock()
WATCH = {"last": None}
CACHE = os.path.join(ROOT, ".imgcache")
IMAGE_WIDTHS = (800, 1280)
PORT = 8770


def read_page(path):
    raw = open(path, encoding="utf-8").read()
    meta, body = {}, raw
    m = re.match(r"---\n(.*?)\n---\n?(.*)", raw, re.S)
    if m:
        body = m.group(2)
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
    return meta, body


def collect_pages():
    pages = []
    for folder, dirs, files in os.walk(CONTENT):
        rel = os.path.relpath(folder, CONTENT).replace("\\", "/")
        if rel.split("/")[0] in ("images", "tools", "files"):
            dirs[:] = []
            continue
        for name in files:
            if not name.endswith(".md"):
                continue
            meta, body = read_page(os.path.join(folder, name))
            parts = [] if rel == "." else rel.split("/")
            if name != "index.md":
                parts = parts + [name[:-3]]
            url = "/" + "".join(p + "/" for p in parts)
            pages.append({
                "file": os.path.relpath(os.path.join(folder, name), CONTENT).replace("\\", "/"),
                "url": url,
                "parts": parts,
                "title": meta.get("title", parts[-1] if parts else "首頁"),
                "order": int(meta.get("order", 100000)),
                "hidden": meta.get("hidden") == "true",
                "summary": meta.get("summary", ""),
                "layout": meta.get("layout", "page"),
                "redirect": meta.get("redirect"),
                "menu": meta.get("menu"),
                "children": meta.get("children") != "false",
                "owner": meta.get("owner") == "true",
                "body": body,
            })
    return pages


def build_tree(pages):
    """資料夾就是選單：不必另外維護目錄。頁面寫 menu 時改放到那個分類，網址不變。"""
    by_url = {p["url"]: p for p in pages}

    def nav_path(p):
        if p["menu"]:
            base = [] if p["menu"] == "/" else p["menu"].split("/")
        else:
            parent = p["parts"][:-1]
            owner = by_url.get("/" + "".join(x + "/" for x in parent))
            base = nav_path(owner) if parent and owner else parent
        return base + p["parts"][-1:]

    for p in pages:
        p["nav"] = nav_path(p) if p["parts"] else []
    by_nav = {tuple(p["nav"]): p for p in pages if p["parts"]}
    nodes = {}

    def node(parts):
        key = tuple(parts)
        if key not in nodes:
            page = by_nav.get(key)
            nodes[key] = {"url": page["url"] if page else None, "page": page, "title": page["title"] if page else parts[-1],
                          "order": page["order"] if page else 100000, "children": [], "hidden": bool(page and page["hidden"]),
                          "owner": bool(page and page["owner"])}
            if not page:  # 只有分類沒有頁面（例如「選單」）時，順序跟著第一個子頁
                nodes[key]["order"] = min((p["order"] for p in pages if p["nav"][:len(parts)] == parts and not p["hidden"]), default=100000)
            if len(parts) > 1:
                node(parts[:-1])["children"].append(nodes[key])
            else:
                top.append(nodes[key])
        return nodes[key]

    top = []
    for p in pages:
        if p["parts"]:
            node(p["nav"])

    def sort(items):
        items.sort(key=lambda n: (n["order"], n["title"]))
        for n in items:
            sort(n["children"])

    sort(top)
    return top, nodes


def esc(t):
    return html.escape(t, quote=True)


def page_link(n):
    p = n["page"]
    if p and p["redirect"]:
        return p["redirect"]
    return n["url"] if p else None


def contains(n, url):
    return n["url"] == url or any(contains(k, url) for k in n["children"])


def render_nav(items, current, depth=0, preview=False):
    out = ['<ul>']
    for n in items:
        if n["hidden"] and not preview:
            continue
        # 本機預覽也列出隱藏頁（平常看不到，調整選單時才淡淡顯示），才能改回顯示
        kids = [k for k in n["children"] if preview or not k["hidden"]]
        link = page_link(n)
        active = current == n["url"]
        inside = contains(n, current)
        # 連到別的網站時另開分頁
        outside = ' target="_blank" rel="noopener"' if link and link.startswith("http") else ""
        label = (f'<a href="{esc(link)}"{" aria-current=page" if active else ""}{outside}>{esc(n["title"])}</a>'
                 if link else f'<span>{esc(n["title"])}</span>')
        attr = ""
        if preview:  # 只有本機預覽才帶這些資料，拖曳存檔時用
            attr = f' data-file="{esc(n["page"]["file"])}"' if n["page"] else f' data-group="{esc(n["title"])}"'
            if n["hidden"]:
                attr += ' data-hidden="1"'
        elif n["owner"]:  # 歐大專區：一般人的選單看不到，歐大登入後 site.js 才打開
            attr = ' class="owner-links" hidden'
        if kids:
            out.append(f'<li{attr}><details{" open" if inside else ""}><summary>{label}</summary>'
                       f'{render_nav(kids, current, depth + 1, preview)}</details></li>')
        else:
            out.append(f'<li{attr}>{label}</li>')
    out.append('</ul>')
    return "".join(out)


def macro(m):
    kind, value = m.group(1), m.group(2).strip()
    if kind == "youtube":
        return (f'<div class="video"><iframe src="https://www.youtube-nocookie.com/embed/{esc(value)}" '
                'title="YouTube 影片" loading="lazy" allowfullscreen></iframe></div>')
    if kind == "tool":
        # [[tool:名稱 plain]]：不要外框，看起來像直接寫在網頁上
        name, _, opt = value.partition(" ")
        plain = " plain" if opt.strip() == "plain" else ""
        return (f'<div class="tool-box{plain}"><iframe class="tool" src="/tools/{esc(name)}.html" '
                f'title="{esc(name)}" loading="lazy"></iframe></div>')
    if kind == "report":
        return (f'<div class="report-box"><iframe src="{esc(value)}" title="即時績效" loading="lazy" '
                'allow="clipboard-write"></iframe></div>')
    # Google 試算表要有這組 sandbox 才顯示得出來，和 Google Sites 內嵌時用的相同
    return (f'<iframe class="embed" src="{esc(value)}" title="內嵌內容" sandbox="allow-scripts allow-popups '
            'allow-forms allow-same-origin allow-popups-to-escape-sandbox allow-downloads allow-modals '
            'allow-storage-access-by-user-activation"></iframe>')


def make_variant(job):
    """壓成 WebP，做好的存在 .imgcache，下次產生網站就不用重做。"""
    path, width, key = job
    cached = os.path.join(CACHE, f"{key}-{width}.webp")
    if not os.path.exists(cached):
        with Image.open(path) as im:
            im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
            if im.width > width:
                im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
            part = f"{cached}.{os.getpid()}.tmp"
            im.save(part, "WEBP", quality=80, method=4)
        os.replace(part, cached)
    return cached


def build_variants(tmp):
    """每張圖做手機用和電腦用兩種大小，回傳 {原圖網址: [(壓縮圖網址, 寬度), ...]}。"""
    os.makedirs(CACHE, exist_ok=True)
    jobs, out = [], {}
    root = os.path.join(CONTENT, "images")
    for folder, _, files in os.walk(root):
        for name in files:
            stem, ext = os.path.splitext(name)
            if ext.lower() not in (".png", ".jpg", ".jpeg", ".webp"):
                continue
            path = os.path.join(folder, name)
            rel = os.path.relpath(path, CONTENT).replace("\\", "/")
            stat = os.stat(path)
            key = hashlib.sha1(f"{rel}|{stat.st_size}|{stat.st_mtime_ns}".encode()).hexdigest()[:16]
            with Image.open(path) as im:
                full = im.width
            widths = sorted({min(w, full) for w in IMAGE_WIDTHS})
            url_dir = "/" + rel.rsplit("/", 1)[0]
            out["/" + rel] = [(f"{url_dir}/{stem}-{w}.webp", w) for w in widths]
            jobs += [((path, w, key), os.path.join(tmp, os.path.dirname(rel), f"{stem}-{w}.webp")) for w in widths]
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count() or 4) as pool:
        for cached, (_, dest) in zip(pool.map(make_variant, [j[0] for j in jobs]), jobs):
            shutil.copyfile(cached, dest)
    return out


def wrap_table(m):
    """大部分是數字的表格置中對齊；最後一欄是合計時另外標出來。"""
    html, cls = m.group(0), "table-wrap"
    plain = lambda cell: re.sub(r"<[^>]+>", "", cell).strip()
    cells = [plain(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", html, re.S)]
    numbers = [c for c in cells if re.fullmatch(r"[-−+]?[\d,.]+%?|—|", c)]
    if cells and len(numbers) / len(cells) > 0.6:
        cls += " nums"
    heads = re.findall(r"<th[^>]*>(.*?)</th>", html, re.S)
    if " nums" in cls and heads and plain(heads[-1]) in ("全年", "合計", "月合計", "總計"):
        cls += " total"
    return f'<div class="{cls}">{html}</div>'


def render_md(body, used, variants):
    body = re.sub(r"^\[\[(youtube|tool|embed|report):(.+?)\]\]\s*$", macro, body, flags=re.M)
    body = re.sub(r"(?<![=\\])==(?=\S)(.+?)(?<=\S)==(?!=)", r'<span class="hl">\1</span>', body)
    md = markdown.Markdown(extensions=["extra", "sane_lists", "nl2br"])
    out = md.convert(body)
    # 外面多包一層負責左右滑，表格本身才能撐滿版面寬度
    out = re.sub(r"<table>.*?</table>", wrap_table, out, flags=re.S)

    def img(m):
        size, tag, src = "", m.group(0), m.group(1)
        if src.startswith("/"):
            used.add(src)
            path = os.path.join(CONTENT, src.lstrip("/"))
            if src.endswith(".svg"):  # 圖解是向量圖，寬度跟著版面走
                return tag.replace("<img ", '<img class="fig" loading="lazy" decoding="async" ')
            if os.path.exists(path):  # 先留好圖片的位置，載入時版面才不會跳動
                with Image.open(path) as im:
                    size = f'width="{im.width}" height="{im.height}" '
                    if im.width >= 1100 and im.width >= im.height * 1.2:
                        size += 'class="wide" '
            if src in variants:
                # sizes 故意寫小一點：高解析手機才不會每張都抓電腦版大圖
                srcset = ", ".join(f'{u.replace(" ", "%20")} {w}w' for u, w in variants[src])
                size += (f'srcset="{srcset}" sizes="(max-width: 640px) 60vw, 860px" data-full="{src}" ')
                tag = tag.replace(f'src="{src}"', f'src="{variants[src][-1][0]}"')
        return tag.replace("<img ", f'<img {size}loading="lazy" decoding="async" ')

    return re.sub(r'<img [^>]*?src="([^"]+)"[^>]*>', img, out)


# 每頁標題下的分享列：手機叫出系統分享選單，電腦就複製連結；LINE 另外一顆
SHARE = ('<div class="share" role="group" aria-label="分享這一頁">'
         '<button type="button" class="share-btn" data-share>分享這一頁</button>'
         '<a class="share-btn line" data-line href="https://social-plugins.line.me/lineit/share" target="_blank" rel="noopener">LINE</a>'
         '<button type="button" class="share-btn" data-copy>複製連結</button>'
         '<span class="share-done" role="status" aria-live="polite"></span></div>')


def crumbs(page, nodes):
    bits = ['<a href="/">首頁</a>']
    for i in range(1, len(page["nav"])):
        n = nodes[tuple(page["nav"][:i])]
        bits.append(f'<a href="{esc(n["url"])}">{esc(n["title"])}</a>' if n["page"] else f'<span>{esc(n["title"])}</span>')
    return '<nav class="crumbs" aria-label="目前位置">' + " / ".join(bits) + "</nav>"


ICONS = {
    "coin": '<circle cx="12" cy="12" r="10"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3"/><path d="M12 17h.01"/>',
    "seesaw": '<path d="M2 9l20-4"/><path d="M12 7l-4 13h8z"/><circle cx="4.5" cy="5" r="2"/><circle cx="19.5" cy="2.5" r="1.5"/>',
    "book": '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>',
    "monitor": '<rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8"/><path d="M12 17v4"/>',
    "sliders": '<path d="M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6"/>',
    "payoff": '<path d="M2 20L8 7h8l6 13"/><path d="M2 14h20" stroke-dasharray="2 3"/>',
    "person": '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
    "download": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="M7 10l5 5 5-5"/><path d="M12 15V3"/>',
    "chat": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    "clock": '<circle cx="12" cy="13" r="8"/><path d="M12 9v4l2 2"/><path d="M5 3L2 6M19 3l3 3"/>',
}

# 首頁大圖上的動畫（座標跟 1120×1120 的圖一樣）：時鐘指針在轉、金幣從錢堆往上冒、閃光
CLOCK = (537.5, 327.5)


def _art_fx():
    coin = ('<g class="face"><circle r="34" fill="#f7c948" stroke="#6b4300" stroke-width="4"/>'
            '<circle r="24" fill="none" stroke="#c98a12" stroke-width="3"/>'
            '<text y="12" text-anchor="middle" font-size="36" font-weight="900" fill="#7a4d00">$</text></g>')
    spark = '<path d="M0-30Q5-5 30 0Q5 5 0 30Q-5 5-30 0Q-5-5 0-30Z"/>'
    def at(cls, x, y, d, inner):
        return f'<g class="{cls}" style="--x:{x}px;--y:{y}px;animation-delay:{d}s">{inner}</g>'
    coins = "".join(at("fx-coin", x, y, d, coin) for x, y, d in
                    ((185, 360, 0), (905, 350, .8), (470, 800, 1.6), (330, 505, 2.4), (690, 860, 3.2)))
    plus = "".join(at("fx-plus", x, y, d, '<text text-anchor="middle">+$</text>') for x, y, d in
                   ((250, 330, 1.2), (950, 320, 2.8), (560, 770, 2)))
    sparks = "".join(at("fx-spark", x, y, d, spark) for x, y, d in
                     ((160, 420, 0), (520, 560, .7), (845, 590, 1.4), (470, 805, 2.1), (935, 405, 2.8), (220, 975, 3.5)))
    cx, cy = CLOCK
    hand = lambda cls, d: f'<g class="fx-hand {cls}"><path d="{d}"/></g>'
    hands = (hand("hour", f"M{cx-6} {cy+12}L{cx-3.5} {cy-30}L{cx-12} {cy-38}L{cx} {cy-58}L{cx+12} {cy-38}L{cx+3.5} {cy-30}L{cx+6} {cy+12}Z")
             + hand("minute", f"M{cx-4.5} {cy+14}L{cx-2.5} {cy-62}L{cx-9} {cy-70}L{cx} {cy-86}L{cx+9} {cy-70}L{cx+2.5} {cy-62}L{cx+4.5} {cy+14}Z")
             + f'<g class="fx-hand second"><path d="M{cx} {cy+18}V{cy-80}"/><circle cx="{cx}" cy="{cy+18}" r="4"/></g>'
             + f'<circle class="fx-hub" cx="{cx}" cy="{cy}" r="11"/><circle cx="{cx}" cy="{cy}" r="4" fill="#efe9d8"/>')
    return (f'<svg class="hero-fx" viewBox="0 0 1120 1120" aria-hidden="true" style="--cx:{cx}px;--cy:{cy}px">'
            f'{sparks}{hands}{coins}{plus}</svg>')


ART_FX = _art_fx()

# 首頁底邊的雙賣損益圖：中間平台賺時間價值，兩邊是 Put、Call 的風險
PAYOFF = ('<svg class="payoff" viewBox="0 0 1200 92" preserveAspectRatio="none" aria-hidden="true">'
          '<path class="payoff-fill" d="M0 92L0 88L400 14H800L1200 88V92Z"/>'
          '<path class="payoff-line" d="M0 88L400 14H800L1200 88"/></svg>'
          '<span class="payoff-tag put" aria-hidden="true">Put</span>'
          '<span class="payoff-tag theta" aria-hidden="true">時間價值</span>'
          '<span class="payoff-tag call" aria-hidden="true">Call</span>')


def card(title, url, summary="", icon=None):
    desc = f"<p>{esc(summary)}</p>" if summary else ""
    badge = f'<span class="card-icon"><svg viewBox="0 0 24 24" aria-hidden="true">{ICONS[icon]}</svg></span>' if icon in ICONS else ""
    return f'<a class="card" href="{esc(url)}">{badge}<div><h3>{esc(title)}</h3>{desc}</div></a>'


def flatten(items):
    for n in items:
        if n["hidden"] or n["owner"]:  # 歐大專區不進上一頁／下一頁、sitemap
            continue
        if n["page"] and not n["page"]["redirect"]:
            yield n
        yield from flatten(n["children"])


def with_base(text, base):
    """網站放在子路徑（例如 /joption-site）時，站內連結都要加上這段。"""
    text = text.replace("{{base}}", base)
    if base:
        text = re.sub(r'\b(href|src|data-full)="/(?!/)', rf'\1="{base}/', text)
        text = re.sub(r'\bsrcset="([^"]*)"', lambda m: 'srcset="' + re.sub(r"(^|, )/", rf"\1{base}/", m.group(1)) + '"', text)
    return text


def sync_dist(tmp, dist):
    """逐檔更新輸出資料夾：Windows 上預覽伺服器開著時，整個資料夾不能直接換掉。"""
    fresh = set()
    for folder, _, files in os.walk(tmp):
        rel = os.path.relpath(folder, tmp)
        os.makedirs(os.path.join(dist, rel), exist_ok=True)
        fresh.add(os.path.normpath(os.path.join(dist, rel)))
        for name in files:
            dest = os.path.join(dist, rel, name)
            fresh.add(os.path.normpath(dest))
            shutil.copyfile(os.path.join(folder, name), dest)
    for folder, dirs, files in os.walk(dist, topdown=False):
        for name in files:
            path = os.path.normpath(os.path.join(folder, name))
            if path not in fresh:
                os.remove(path)
        for name in dirs:
            path = os.path.normpath(os.path.join(folder, name))
            if path not in fresh:
                os.rmdir(path)
    shutil.rmtree(tmp, ignore_errors=True)


def write_meta(rel, **changes):
    """只改頁面開頭的設定，內文一個字都不動。值是 None 就拿掉那一項。"""
    path = os.path.join(CONTENT, rel)
    raw = open(path, encoding="utf-8", newline="").read()
    m = re.match(r"---\n(.*?)\n---\n", raw, re.S)
    meta = dict(line.split(":", 1) for line in m.group(1).splitlines() if ":" in line)
    meta = {k.strip(): v.strip() for k, v in meta.items()}
    for key, value in changes.items():
        if value is None:
            meta.pop(key, None)
        else:
            meta[key] = value
    text = "---\n" + "".join(f"{k}: {v}\n" for k, v in meta.items()) + "---\n" + raw[m.end():]
    if text != raw:
        part = f"{path}.{os.getpid()}.tmp"
        open(part, "w", encoding="utf-8", newline="").write(text)
        os.replace(part, path)


def save_order(items):
    """把拖曳後的選單寫回各頁的 order、menu、hidden，並刪掉標記刪除的頁。內容對不起來就整批不存。"""
    pages = collect_pages()
    top, nodes = build_tree(pages)
    by_file = {p["file"]: p for p in pages}
    by_url = {p["url"]: p for p in pages}
    groups = {n["title"] for n in nodes.values() if not n["page"]}

    def listed(rows):
        for n in rows:
            if n["page"]:
                yield n["page"]["file"]
            yield from listed(n["children"])

    new_nav, seq, hide, delete = {}, [], {}, []

    def walk(rows, parent):
        if not isinstance(rows, list):
            raise ValueError("資料格式不對")
        for row in rows:
            file, group = row.get("file"), row.get("group")
            kids = row.get("children", [])
            if file in by_file:
                path = parent + by_file[file]["parts"][-1:]
                new_nav[file] = path
                seq.append(file)
                hide[file] = bool(row.get("hidden"))
                if row.get("delete"):
                    if kids and not all(k.get("delete") for k in kids):
                        raise ValueError(f"「{by_file[file]['title']}」裡面還有頁面，先把它們移出來或一起刪掉")
                    delete.append(file)
            elif group in groups:
                path = parent + [group]
            else:
                raise ValueError("選單裡有不認識的項目，請重新整理後再試")
            walk(kids, path)

    walk(items, [])
    if len(seq) != len(set(seq)) or set(seq) != set(listed(top)):
        raise ValueError("選單和目前的檔案對不起來，請重新整理後再試")
    paths = [tuple(v) for f, v in new_nav.items() if f not in delete]
    if len(paths) != len(set(paths)):
        raise ValueError("同一個分類裡有兩個同名的頁面")

    changes = []
    keep = [f for f in seq if f not in delete]
    for i, file in enumerate(keep):
        p = by_file[file]
        folder = p["parts"][:-1]
        owner = by_url.get("/" + "".join(x + "/" for x in folder)) if folder else None
        default = (new_nav.get(owner["file"], owner["nav"]) if owner else folder)
        wanted = new_nav[file][:-1]
        menu = None if wanted == default else ("/".join(wanted) or "/")
        changes.append((file, str((i + 1) * 10), menu, "true" if hide[file] else None))
    for file, order, menu, hidden in changes:
        write_meta(file, order=order, menu=menu, hidden=hidden)

    removed = []
    for file in delete:
        os.remove(os.path.join(CONTENT, file))
        removed.append(by_file[file]["title"])
    # 頁面專用的圖片資料夾，沒有別頁在用就一起刪
    remaining = [p for p in pages if p["file"] not in delete]
    for file in delete:
        stem = by_file[file]["parts"][-1]
        folder = os.path.join(CONTENT, "images", stem)
        if os.path.isdir(folder) and not any(f"/images/{stem}/" in p["body"] for p in remaining):
            shutil.rmtree(folder)
        # 頁面裡內嵌的互動工具，也是沒有別頁在用就刪
        for name in re.findall(r"\[\[tool:([^\]]+)\]\]", by_file[file]["body"]):
            tool = os.path.join(CONTENT, "tools", name.strip() + ".html")
            if os.path.isfile(tool) and not any(f"[[tool:{name}]]" in p["body"] for p in remaining):
                os.remove(tool)
    return {"pages": len(changes), "removed": removed, "hidden": sum(1 for c in changes if c[3])}


def build(base=None, preview=False):
    dist = PREVIEW if preview else DIST
    admin = ""
    if preview:
        admin = f'<script src="{SORTABLE_URL}"></script><script>{open(ADMIN_JS, encoding="utf-8").read()}</script>'
    site = tomllib.load(open(os.path.join(ROOT, "site.toml"), "rb"))
    site_url = site["url"].rstrip("/")
    parsed = urllib.parse.urlparse(site_url)
    if base is None:
        base = parsed.path
    template = open(os.path.join(THEME, "page.html"), encoding="utf-8").read()
    # 樣式改了版本號就變，訪客才不會一直看到瀏覽器存著的舊版
    digest = hashlib.sha1()
    for name in ("site.css", "site.js"):
        digest.update(open(os.path.join(THEME, name), "rb").read())
    template = template.replace("{{ver}}", digest.hexdigest()[:8])
    pages = collect_pages()
    by_url = {p["url"]: p for p in pages}
    tree, nodes = build_tree(pages)
    order = list(flatten(tree))
    position = {n["url"]: i for i, n in enumerate(order)}
    tmp = f"{dist}.tmp{os.getpid()}"
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)

    for folder in ("images", "tools", "files"):
        src = os.path.join(CONTENT, folder)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(tmp, folder))
    shutil.copytree(THEME, os.path.join(tmp, "assets"), ignore=shutil.ignore_patterns("page.html"))
    variants = build_variants(tmp)
    tools = os.path.join(tmp, "tools")
    for name in os.listdir(tools) if os.path.isdir(tools) else []:
        path = os.path.join(tools, name)
        code = open(path, encoding="utf-8").read()
        open(path, "w", encoding="utf-8", newline="\n").write(with_base(code, base))

    foot = "".join(f'<a href="{esc(l["url"])}" rel="noopener">{esc(l["title"])}</a>' for l in site["footer_links"])
    search, used, html_pages = [], set(), {}
    for p in pages:
        if p["redirect"]:
            continue
        content = render_md(p["body"], used, variants)
        node = next((n for n in order if n["url"] == p["url"]), None)
        extra = ""
        kids = sorted((q for q in pages if q["nav"][:-1] == p["nav"] and q["parts"] and not q["hidden"] and not q["redirect"]),
                      key=lambda q: (q["order"], q["title"]))
        if kids and p["layout"] != "home" and p["children"]:
            extra = '<section class="children"><h2>本單元內容</h2><div class="cards">' + "".join(
                card(k["title"], k["url"], k["summary"]) for k in kids) + "</div></section>"
        pager = ""
        if node:
            i = position[p["url"]]
            prev_n = order[i - 1] if i else None
            next_n = order[i + 1] if i + 1 < len(order) else None
            pager = '<nav class="pager" aria-label="上一頁與下一頁">'
            pager += f'<a class="prev" href="{esc(prev_n["url"])}"><small>上一頁</small>{esc(prev_n["title"])}</a>' if prev_n else "<span></span>"
            pager += f'<a class="next" href="{esc(next_n["url"])}"><small>下一頁</small>{esc(next_n["title"])}</a>' if next_n else "<span></span>"
            pager += "</nav>"
        if p["layout"] == "home":
            cards = "".join(card(c["title"], c["url"], c.get("summary", ""), c.get("icon")) for c in site["home_cards"])
            visits = ('<div class="visits" hidden aria-label="訪客人數">' + "".join(
                f'<div class="visit"><b data-k="{k}">–</b><span>{label}</span></div>'
                for k, label in (("today", "今天人數"), ("online", "在線人數"), ("total", "累積人數"))) + "</div>")
            main = (f'<div class="home-body">{visits}<div class="prose">{content}</div>'
                    f'<div class="cards home-cards">{cards}</div></div>')
            art = variants[site["hero_art"]]
            srcset = ", ".join(f"{u} {w}w" for u, w in art)
            hero = (f'<section class="hero"><div class="hero-inner"><div class="hero-copy">'
                    f'<p class="hero-kicker">{esc(site["hero_kicker"])}</p>'
                    f'<h1><b>{esc(site["hero_brand"])}</b>{esc(site["hero_title"])}</h1>'
                    f'<p class="hero-slogan">{esc(site["hero_slogan"])}</p></div>'
                    f'<div class="hero-art"><img src="{art[0][0]}" srcset="{srcset}" sizes="(max-width: 640px) 72vw, 460px" '
                    f'width="1120" height="1120" alt="" fetchpriority="high">{ART_FX}</div></div>{PAYOFF}</section>')
            body_class, full_title = "home", site["name"]
        else:
            # 下載頁：下載鈕放在標題正下方，連分享列都排在它後面
            # 內文有寫 <!--share--> 的頁（免費版頁），分享列就放在那個位置
            top = (re.match(r'(.*?)<!--share-->', content, re.S)
                   or re.match(r'\s*(<div class="dl-top[ "].*?</div>)', content, re.S))
            dl_top = top.group(1) if top else ""
            if top:
                content = content[top.end():]
            main = (f'{crumbs(p, nodes)}<article class="prose"><h1>{esc(p["title"])}</h1>{dl_top}{"" if p["owner"] else SHARE}{content}</article>'
                    f'{extra}{pager}')
            hero, body_class = "", "doc owner-only" if p["owner"] else "doc"
            full_title = f'{p["title"]} | {site["name"]}'
        html_pages[p["url"]] = (template
                                .replace("{{title}}", esc(full_title))
                                .replace("{{description}}", esc(p["summary"] or site["description"]))
                                .replace("{{canonical}}", esc(site_url + p["url"]))
                                .replace("{{og_image}}", esc(site_url + site.get("og_image", site["hero_art"])))
                                .replace("{{site_name}}", esc(site["name"]))
                                .replace("{{logo}}", esc(site["logo"]))
                                .replace("{{ga_id}}", esc(site.get("ga_id", "")))
                                .replace("{{counter}}", esc(site.get("counter_url", "")))
                                .replace("{{nav}}", render_nav(tree, p["url"], preview=preview))
                                .replace("{{hero}}", hero)
                                .replace("{{body_class}}", body_class)
                                .replace("{{robots}}", '<meta name="robots" content="noindex">' if p["hidden"] or p["owner"] else "")
                                .replace("{{main}}", main)
                                .replace("{{footer_links}}", foot))
        if not p["hidden"] and not p["owner"]:  # 歐大專用頁不進搜尋
            text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(content))).strip()
            search.append({"t": p["title"], "u": base + p["url"], "x": text})

    # 檢查站內連結與圖片，打錯檔名時才不會默默壞掉
    problems = []
    known = {p["url"] for p in pages}
    for url, page_html in html_pages.items():
        for href in re.findall(r'href="(/[^"#?]*)', page_html):
            target = html.unescape(href)
            if target.startswith("/assets/") or os.path.exists(os.path.join(CONTENT, target.lstrip("/"))):
                continue
            if (target if target.endswith("/") else target + "/") not in known:
                problems.append(f"{url} 連到不存在的頁面：{target}")
    for src in sorted(used):
        if not os.path.exists(os.path.join(CONTENT, src.lstrip("/"))):
            problems.append(f"找不到圖片：{src}")

    for url, page_html in html_pages.items():
        dest = os.path.join(tmp, url.lstrip("/"), "index.html")
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        open(dest, "w", encoding="utf-8", newline="\n").write(with_base(page_html, base).replace("</body>", admin + "</body>"))
    for p in pages:
        if p["redirect"]:
            dest = os.path.join(tmp, p["url"].lstrip("/"), "index.html")
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            outside = p["redirect"].startswith("http")
            target = p["redirect"] if outside else base + p["redirect"]
            canon = p["redirect"] if outside else site_url + p["redirect"]
            open(dest, "w", encoding="utf-8", newline="\n").write(
                f'<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url={esc(target)}">'
                f'<link rel="canonical" href="{esc(canon)}"><title>{esc(p["title"])}</title>')

    json.dump(search, open(os.path.join(tmp, "search.json"), "w", encoding="utf-8"), ensure_ascii=False)
    notfound = template.replace("{{title}}", "找不到頁面").replace("{{description}}", "").replace("{{canonical}}", esc(site_url + "/")) \
        .replace("{{site_name}}", esc(site["name"])).replace("{{logo}}", esc(site["logo"])) \
        .replace("{{ga_id}}", "").replace("{{counter}}", "").replace("{{nav}}", render_nav(tree, "")).replace("{{hero}}", "").replace("{{body_class}}", "doc").replace("{{robots}}", "") \
        .replace("{{main}}", '<article class="prose"><h1>找不到這個頁面</h1><p>網址可能已經更動，請從左側選單或搜尋找找看，或<a href="/">回首頁</a>。</p></article>') \
        .replace("{{footer_links}}", foot)
    open(os.path.join(tmp, "404.html"), "w", encoding="utf-8", newline="\n").write(with_base(notfound, base))
    urls = "".join(f"<url><loc>{esc(site_url + n['url'])}</loc></url>" for n in order)
    open(os.path.join(tmp, "sitemap.xml"), "w", encoding="utf-8").write(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>')
    open(os.path.join(tmp, "robots.txt"), "w", encoding="utf-8").write(f"User-agent: *\nAllow: /\nSitemap: {site_url}/sitemap.xml\n")
    if not parsed.netloc.endswith(".github.io"):
        open(os.path.join(tmp, "CNAME"), "w", encoding="utf-8").write(parsed.netloc + "\n")
    open(os.path.join(tmp, ".nojekyll"), "w").close()

    sync_dist(tmp, dist)
    print(f"完成：{len(html_pages)} 頁、{len(used)} 張圖")
    for line in problems:
        print("注意：" + line)
    return problems


def snapshot():
    state = {}
    for base in (CONTENT, THEME):
        for folder, _, files in os.walk(base):
            for name in files:
                path = os.path.join(folder, name)
                state[path] = os.path.getmtime(path)
    state["site"] = os.path.getmtime(os.path.join(ROOT, "site.toml"))
    state["admin"] = os.path.getmtime(ADMIN_JS)
    return state


def watch():
    WATCH["last"] = snapshot()
    while True:
        time.sleep(1)
        with BUILD_LOCK:
            now = snapshot()
            if now != WATCH["last"]:
                WATCH["last"] = now
                try:
                    build("", preview=True)
                except Exception as e:
                    print("產生失敗：", e)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    # 本機預覽一律從根目錄開，不用管正式網址的子路徑
    serving = "--serve" in sys.argv
    problems = build("" if serving else None, preview=serving)
    if serving:
        threading.Thread(target=watch, daemon=True).start()

        class Handler(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *a, **k):
                super().__init__(*a, directory=PREVIEW, **k)

            def log_message(self, *a):
                pass

            def end_headers(self):
                self.send_header("Cache-Control", "no-store")
                super().end_headers()

            def reply(self, status, **data):
                body = json.dumps(data, ensure_ascii=False).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_POST(self):
                # 只接受這台電腦上、預覽頁面自己送來的存檔，其他網站不能改內容
                host = self.headers.get("Host", "")
                if (self.path != "/__order" or host not in (f"localhost:{PORT}", f"127.0.0.1:{PORT}")
                        or self.headers.get("Origin") != f"http://{host}"
                        or self.headers.get("Content-Type") != "application/json"):
                    return self.reply(403, error="不接受這個請求")
                size = int(self.headers.get("Content-Length") or 0)
                if not 0 < size < 1_000_000:
                    return self.reply(400, error="資料大小不對")
                try:
                    items = json.loads(self.rfile.read(size))
                    with BUILD_LOCK:
                        result = save_order(items)
                        problems = build("", preview=True)
                        WATCH["last"] = snapshot()
                except (ValueError, KeyError, TypeError, AttributeError) as e:
                    return self.reply(400, error=str(e))
                self.reply(200, ok=True, problems=problems, **result)

        print(f"預覽網址：http://localhost:{PORT}/")
        server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
        if "--open" in sys.argv:
            webbrowser.open(f"http://localhost:{PORT}/")
        server.serve_forever()
