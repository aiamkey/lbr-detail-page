#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LBR「一张图读懂」精确排版渲染器

把文案 + 配图按统一卡片模板渲染成 PNG，避免 AI 重绘导致：
  - 卡片规格不一致（小卡/横卡混搭）
  - 中文错别字、残留别的产品文案
  - 产品图被画错

用法:
    python render_layout.py --config config.json --outdir ./out

config.json 见 templates/layout/config.example.json
依赖: Pillow；本机 Chrome / Chromium / Edge（或用 CHROME_PATH 指定）
"""
import argparse
import glob
import json
import math
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
TPL_CSS = os.path.join(SKILL, 'templates', 'layout', 'style.css')

# 与 style.css 严格对应的版式常量（改 CSS 必须同步改这里）
W = 1024
HEAD_H = 202          # padding-top 60 + kicker 28 + 12 + h1 70 + hero margin 32
HERO_H = 452
GRID_MARGIN = 24
CARD_H = 366
CARD_GAP = 20
FOOT = 56
BANNER_MARGIN = 34
BANNER_H = 176


def find_chrome():
    cands = []
    if os.environ.get('CHROME_PATH'):
        cands.append(os.environ['CHROME_PATH'])
    cands += [
        r'C:\Program Files\Google\Chrome\Application\chrome.exe',
        r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
        r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
        r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
        '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
        '/usr/bin/google-chrome',
        '/usr/bin/chromium',
    ]
    cands += glob.glob(os.path.expanduser(
        '~/AppData/Local/ms-playwright/chromium-*/chrome-win64/chrome.exe'))
    cands += glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium-*/chrome-linux/chrome'))
    for c in cands:
        if c and os.path.exists(c):
            return c
    raise SystemExit('未找到 Chrome/Chromium/Edge，请设置环境变量 CHROME_PATH')


def file_url(path):
    p = os.path.abspath(path).replace('\\', '/')
    return 'file:///' + p.lstrip('/') if not p.startswith('/') else 'file://' + p


def card(feature):
    """feature: {title, desc, image}；title 不含感叹号，脚本统一补绿色「！」"""
    title = feature['title']
    if title.endswith('！'):
        title = title[:-1]
    desc = feature['desc']
    if '<br' not in desc:
        desc = desc.replace('，', '，<br>', 1)
    return f'''    <div class="card">
      <div class="ph"><img src="{file_url(feature['image'])}" alt=""></div>
      <div class="bd">
        <h3>{title}<b>！</b></h3>
        <p>{desc}</p>
      </div>
    </div>'''


def page_html(css, body, cls, height):
    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<style>
{css}
</style>
</head>
<body>
<div class="page {cls}" style="height:{height}px">
{body}
</div>
</body>
</html>
'''


def shot(chrome, html_path, out_png, height):
    # Chromium 的 --screenshot 不识别相对路径（会写到自身安装目录），必须绝对路径
    out_png = os.path.abspath(out_png)
    shot_raw = out_png + '.raw.png'
    cmd = [
        chrome, '--headless=new', '--disable-gpu', '--hide-scrollbars',
        '--allow-file-access-from-files', '--force-device-scale-factor=2',
        f'--window-size={W},{height}', '--virtual-time-budget=5000',
        f'--screenshot={shot_raw}', file_url(html_path),
    ]
    subprocess.run(cmd, capture_output=True, timeout=180)
    if not os.path.exists(shot_raw):
        raise RuntimeError('截图失败: ' + html_path)
    from PIL import Image
    im = Image.open(shot_raw).convert('RGB')
    im = im.resize((W, height), Image.LANCZOS)
    im.save(out_png, quality=95)
    os.remove(shot_raw)
    return out_png


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--config', required=True)
    ap.add_argument('--outdir', default='.')
    ap.add_argument('--prefix', default='out')
    args = ap.parse_args()

    cfg = json.load(open(args.config, encoding='utf-8'))
    base = os.path.dirname(os.path.abspath(args.config))

    def resolve(p):
        return p if os.path.isabs(p) else os.path.normpath(os.path.join(base, p))

    feats = [dict(f, image=resolve(f['image'])) for f in cfg['features']]
    if len(feats) < 2:
        raise SystemExit('features 至少 2 个')

    os.makedirs(args.outdir, exist_ok=True)
    css = open(TPL_CSS, encoding='utf-8').read()
    chrome = find_chrome()
    tmp = tempfile.mkdtemp(prefix='lbrlayout_')
    outs = []

    # ---- 第一屏：主图 + 前 4 个功效卡 ----
    first = feats[:4]
    rest = feats[4:]
    rows1 = math.ceil(len(first) / 2)
    h1 = HEAD_H + HERO_H + GRID_MARGIN + rows1 * CARD_H + (rows1 - 1) * CARD_GAP + FOOT

    specs = ''.join(f'<span>{s}</span>' for s in cfg.get('specs', []))
    body1 = f'''  <div class="head">
    <div class="kicker">{cfg["kicker"]}</div>
    <div class="h1">{cfg["product"]}</div>
  </div>

  <div class="hero">
    <div class="ring r3"></div>
    <div class="ring r2"></div>
    <div class="ring r1"></div>
    <img class="prod" src="{file_url(resolve(cfg["hero_image"]))}" alt="">
    <div class="specs">{specs}</div>
  </div>

  <div class="grid">
{chr(10).join(card(f) for f in first)}
  </div>'''
    p1 = os.path.join(tmp, 's2.html')
    open(p1, 'w', encoding='utf-8').write(page_html(css, body1, 's2', h1))
    outs.append(shot(chrome, p1, os.path.join(args.outdir, args.prefix + '_s2.png'), h1))

    # ---- 后续屏：剩余功效卡 + 底部横幅 ----
    if rest:
        chunks = [rest[i:i + 4] for i in range(0, len(rest), 4)]
        for idx, chunk in enumerate(chunks, start=3):
            rows = math.ceil(len(chunk) / 2)
            h = rows * CARD_H + (rows - 1) * CARD_GAP + BANNER_MARGIN
            banner = ''
            if idx == 2 + len(chunks):
                h += BANNER_H + 60   # .s3 的 padding-bottom 是 60px
                banner = f'''  <div class="banner">
    <div class="b-top">{cfg["banner"]["small"]}</div>
    <div class="b-main">{cfg["banner"]["big"]}</div>
  </div>'''
            else:
                h += FOOT
            body = f'''  <div class="grid">
{chr(10).join(card(f) for f in chunk)}
  </div>
{banner}'''
            p = os.path.join(tmp, f's{idx}.html')
            open(p, 'w', encoding='utf-8').write(page_html(css, body, 's3', h))
            outs.append(shot(chrome, p, os.path.join(args.outdir, f'{args.prefix}_s{idx}.png'), h))

    for o in outs:
        from PIL import Image
        print('OK', o, Image.open(o).size)


if __name__ == '__main__':
    main()
