# -*- coding: utf-8 -*-
"""
render_tile_grid.py — 渲染 LBR P2「一张图读懂」拼贴网格

用法：
    python render_tile_grid.py --config cfg.json --outdir ./out
    python render_tile_grid.py --config cfg.json --outdir ./out --html-only

做四件事：
 1. 校验配置（hero 必须在左列首位、深卡 ≤1 且只在右列、白卡不相邻）
 2. 拉平两列高度（短列按比例放大，保证底部齐平）
 3. 生成 HTML → 无头 Chromium 2x 截图 → 缩到 1024 宽
 4. 裁掉底部多余空白

依赖：Pillow。Chromium 路径用 CHROME_PATH 指定，或用默认值。
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

from PIL import Image

DEFAULT_CHROME = r"C:/Users/张宇/AppData/Local/ms-playwright/chromium-1223/chrome-win64/chrome.exe"

CSS_HEAD = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8">
<link rel="stylesheet" href="{css}">
</head><body><div class="page">
"""

CSS_TAIL = """
</div></body></html>
"""


def warn(msg):
    print("  [warn] " + msg)


_ASSET_BASE = [os.getcwd()]


def set_base(p):
    _ASSET_BASE[0] = p


def to_url(path, base=None):
    """相对路径按配置所在目录解析，转成绝对 file:// URL，避免 HTML 换目录后图片 404。"""
    if not path:
        return ""
    if path.startswith(("http://", "https://", "data:", "file:")):
        return path
    base = base or _ASSET_BASE[0]
    p = path if os.path.isabs(path) else os.path.join(base, path)
    p = os.path.normpath(p)
    if not os.path.exists(p):
        warn("图片不存在，会被渲染成空：%s" % p)
    return "file:///" + p.replace("\\", "/")


def validate(cfg):
    left, right = cfg.get("left", []), cfg.get("right", [])
    if not left or not right:
        sys.exit("配置里 left / right 两列都不能为空")
    if left[0].get("type") != "hero":
        warn("左列第一张不是 hero（产品主卡）—— 规则要求如此，请确认")
    heroes = [c for c in left + right if c.get("type") == "hero"]
    if len(heroes) > 1:
        warn("出现 %d 张 hero，只允许 1 张" % len(heroes))
    darks = [c for c in left + right if c.get("type") == "dark"]
    if len(darks) > 1:
        warn("深卡 %d 张，只允许 1 张" % len(darks))
    if any(c.get("type") == "dark" for c in left):
        warn("深卡在左列，规则要求放右列")
    for col, name in ((left, "left"), (right, "right")):
        for i in range(len(col) - 1):
            if col[i].get("type") == "copy" and col[i + 1].get("type") == "copy":
                warn("%s 列第 %d/%d 张白卡相邻，中间应隔图卡或深卡" % (name, i + 1, i + 2))


def balance(cfg, gap=16):
    """把两列总高拉到一致：短列按比例放大。返回 (left_hs, right_hs)。"""
    left = [int(c.get("h", 320)) for c in cfg["left"]]
    right = [int(c.get("h", 320)) for c in cfg["right"]]
    lh = sum(left) + gap * (len(left) - 1)
    rh = sum(right) + gap * (len(right) - 1)
    target = int(cfg.get("grid_height") or max(lh, rh))

    def scale(hs, cur):
        if cur >= target or cur == 0:
            return hs, cur
        k = (target - gap * (len(hs) - 1)) / float(sum(hs))
        out = [int(round(h * k)) for h in hs]
        return out, sum(out) + gap * (len(out) - 1)

    left, lh = scale(left, lh)
    right, rh = scale(right, rh)
    if abs(lh - rh) > 20:
        warn("两列总高差 %dpx（>20），建议微调 grid_height 或单卡 h" % abs(lh - rh))
    print("  列高：左 %d / 右 %d（目标 %d）" % (lh, rh, target))
    return left, right


def orbit_svg(text, highlights, w, h):
    """产品主卡的环绕英文：整圈圆形路径，按卡片实际尺寸算半径。"""
    cx, cy = w / 2.0, h * 0.52
    r = min(w * 0.44, h * 0.38)
    words = text.split(" ")
    spans = []
    for word in words:
        color = "#1e9e4a" if any(k.lower() in word.lower() for k in highlights) else "#d8d8d8"
        spans.append('<tspan fill="%s">%s </tspan>' % (color, word))
    body = "".join(spans)
    fs = max(30, int(min(w, h) * 0.062))
    return (
        '<svg class="orbit" viewBox="0 0 %d %d" width="100%%" height="100%%">'
        '<defs><path id="oc" d="M %.1f,%.1f m -%.1f,0 a %.1f,%.1f 0 1,1 %.1f,0 '
        'a %.1f,%.1f 0 1,1 -%.1f,0"/></defs>'
        '<text font-size="%d" font-weight="700" letter-spacing="%d">'
        '<textPath href="#oc" startOffset="10%%">%s</textPath>'
        "</text></svg>"
    ) % (w, h, cx, cy, r, r, r, 2 * r, r, r, 2 * r, fs, int(fs * 0.14), body)


def render_card(c, h, colw=618):
    t = c.get("type", "copy")
    title = c.get("title", "")
    body = c.get("body", "")
    style = ' style="height:%dpx"' % h

    if t == "hero":
        return (
            '<div class="card card--hero"%s>%s'
            '<div class="floor"></div>'
            '<img class="prod" src="%s" alt="">'
            "</div>"
        ) % (style, orbit_svg(c.get("orbit_text", ""), c.get("orbit_highlight", []), colw, h),
             to_url(c.get("image", "")))

    if t == "photo":
        strip = c.get("strip")
        cls = "card card--photo"
        if strip:
            cls += " has-strip"
        elif c.get("sub"):
            cls += " has-sub"
        inner = '<img src="%s" alt=""><div class="scrim"></div>' % to_url(c.get("image", ""))
        inner += '<div class="shot-title">%s</div>' % title
        if strip:
            inner += '<div class="strip">%s</div>' % strip
        elif c.get("sub"):
            inner += '<div class="shot-sub">%s</div>' % c["sub"]
        return '<div class="%s"%s>%s</div>' % (cls, style, inner)

    if t == "dark":
        prods = ""
        for p in c.get("products", []):
            vpos = ("bottom:%s" % p["bottom"]) if p.get("bottom") else ("top:%s" % p.get("top", "30%"))
            prods += (
                '<img class="prod" src="%s" style="%s;left:%s;width:%s;'
                'transform:rotate(%sdeg)" alt="">'
            ) % (to_url(p.get("image", "")), vpos, p.get("left", "20%"),
                 p.get("width", "42%"), p.get("rotate", 0))
        bands = ""
        for b in c.get("bands", []):
            bands += (
                '<div class="band" style="top:%s;transform:rotate(%sdeg)">%s</div>'
            ) % (b.get("top", "40%"), b.get("rotate", -8), b.get("text", ""))
        return (
            '<div class="card card--dark"%s>%s%s'
            '<div class="inner"><h3>%s</h3><div class="under"></div><p>%s</p></div>'
            "</div>"
        ) % (style, prods, bands, title, body)

    if t == "bar":
        return (
            '<div class="card card--bar"%s><div class="inner"><h3>%s</h3>'
            '<p>%s</p></div><div class="bar"></div></div>'
        ) % (style, title, body)

    # copy
    deco = ""
    if c.get("script"):
        deco += '<div class="deco-script">%s</div>' % c["script"]
    if c.get("deco"):
        deco += '<div class="deco-big">%s</div>' % c["deco"]
    art = ""
    if c.get("art"):
        art = ('<img src="%s" style="position:absolute;right:18px;bottom:14px;'
               'width:52%%;z-index:2" alt="">') % to_url(c["art"])
    return (
        '<div class="card card--copy"%s>%s%s'
        '<div class="inner"><h3>%s</h3><div class="under"></div><p>%s</p></div>'
        "</div>"
    ) % (style, deco, art, title, body)


def build_html(cfg, left_hs, right_hs, css_href):
    out = [CSS_HEAD.format(css=css_href)]
    out.append('<div class="head"><div class="kicker">%s</div>' % cfg.get("kicker", "一张图读懂"))
    out.append('<div class="title">%s</div>' % cfg.get("product", ""))
    out.append('<div class="rule"></div></div>')

    out.append('<div class="grid">')
    out.append('<div class="col col--left">')
    for c, h in zip(cfg["left"], left_hs):
        out.append(render_card(c, h, 618))
    out.append("</div>")
    out.append('<div class="col col--right">')
    for c, h in zip(cfg["right"], right_hs):
        out.append(render_card(c, h, 422))
    out.append("</div></div>")

    b = cfg.get("banner")
    if b:
        out.append('<div class="footer-banner"><div class="tray"></div>')
        out.append('<div class="f-brand">%s</div>' % b.get("brand", ""))
        for ln in b.get("lines", []):
            out.append('<div class="f-main">%s</div>' % ln)
        out.append("</div>")

    fn = cfg.get("footnote") or []
    if fn:
        out.append('<ul class="footnote">')
        for i, s in enumerate(fn, 1):
            out.append("<li><b>%d.</b><span>%s</span></li>" % (i, s))
        out.append("</ul>")

    out.append(CSS_TAIL)
    return "\n".join(out)


def shoot(html_path, out_png, width, chrome):
    """无头 Chromium 2x 截图。--screenshot 只认绝对路径。"""
    html_path = os.path.abspath(html_path)
    out_png = os.path.abspath(out_png)
    # 给足高度，稍后裁
    probe_h = 6000
    cmd = [
        chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
        "--force-device-scale-factor=2", "--window-size=%d,%d" % (width, probe_h),
        "--screenshot=" + out_png,
        "file:///" + html_path.replace("\\", "/"),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, errors="ignore")
    if not os.path.exists(out_png):
        print((r.stdout or "")[-800:])
        print((r.stderr or "")[-800:])
        sys.exit("Chromium 截图失败，检查 CHROME_PATH")


def trim_bottom(png, target_w, bg_tol=8):
    im = Image.open(png).convert("RGB")
    im = im.resize((target_w, int(round(im.height * target_w / im.width))), Image.LANCZOS)
    px = im.load()
    bg = px[4, 4]
    h = im.height
    last = h - 1
    for y in range(h - 1, 0, -1):
        row_hit = False
        for x in range(0, target_w, 7):
            p = px[x, y]
            if abs(p[0] - bg[0]) + abs(p[1] - bg[1]) + abs(p[2] - bg[2]) > bg_tol:
                row_hit = True
                break
        if row_hit:
            last = y
            break
    out = im.crop((0, 0, target_w, min(h, last + int(target_w * 0.05))))
    out.save(png)
    return out.size


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--outdir", default="./out")
    ap.add_argument("--chrome", default=os.environ.get("CHROME_PATH", DEFAULT_CHROME))
    ap.add_argument("--template", default=os.path.join(os.path.dirname(__file__),
                                                      "..", "templates", "tile-grid", "style.css"))
    ap.add_argument("--html-only", action="store_true")
    a = ap.parse_args()

    cfg = json.load(open(a.config, encoding="utf-8"))
    os.makedirs(a.outdir, exist_ok=True)
    # 资源路径按配置文件所在目录解析（img/ 通常与 config 同级）
    set_base(os.path.dirname(os.path.abspath(a.config)))

    print("[1/4] 校验配置")
    validate(cfg)

    print("[2/4] 拉平列高")
    left_hs, right_hs = balance(cfg)

    print("[3/4] 生成 HTML")
    css_src = os.path.abspath(a.template)
    if not os.path.exists(css_src):
        sys.exit("找不到模板 CSS: " + css_src)
    # 把 CSS 拷到输出目录，图片相对路径才能对上
    shutil.copy2(css_src, os.path.join(a.outdir, "style.css"))
    cfg["_base"] = a.outdir  # 图片路径相对 outdir
    html = build_html(cfg, left_hs, right_hs, "style.css")
    hp = os.path.join(a.outdir, "p2.html")
    open(hp, "w", encoding="utf-8").write(html)
    print("  " + hp)

    if a.html_only:
        print("仅生成 HTML，跳过渲染")
        return

    if not os.path.exists(a.chrome):
        sys.exit("找不到 Chromium：%s\n用 --chrome 或 CHROME_PATH 指定" % a.chrome)

    print("[4/4] 渲染")
    raw = os.path.join(a.outdir, "_p2_raw.png")
    shoot(hp, raw, 1150, a.chrome)
    dst = os.path.join(a.outdir, cfg.get("output", "p2.png"))
    shutil.move(raw, dst)
    size = trim_bottom(dst, int(cfg.get("target_width", 1024)))
    print("完成：%s  %dx%d" % (dst, size[0], size[1]))


if __name__ == "__main__":
    main()
