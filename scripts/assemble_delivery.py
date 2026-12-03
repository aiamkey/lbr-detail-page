# -*- coding: utf-8 -*-
"""v3 收尾：统一尺寸 -> 拼长图 -> 覆盖图层源 -> 组装分层PSD -> 缩略图 -> 校验"""
import os, shutil, subprocess, sys
from PIL import Image
from psd_tools import PSDImage

WORK = r"C:\Users\张宇\WorkBuddy\2026-12-02-15-47-55\output\fani\work"
OUT = r"C:\Users\张宇\WorkBuddy\2026-12-02-15-47-55\output\fani"
PROJ = r"C:\Users\张宇\.workbuddy\skills\bggg-creator-image2psd\projects\20261202_fani_detail"
SKILL_SCRIPT = r"C:\Users\张宇\.workbuddy\skills\bggg-creator-image2psd\scripts\image2psd.py"

W, H = 1024, 1536
NAMES = ["s1", "s2", "s3", "s4", "s5", "s6", "s7", "s8", "s9"]
FINAL = os.path.join(WORK, "v3_final")
os.makedirs(FINAL, exist_ok=True)

final_files = []
for n in NAMES:
    cand = os.path.join(WORK, "out_%s_v3.png" % n)
    if not os.path.exists(cand) or os.path.getsize(cand) < 5000:
        cand = os.path.join(WORK, "out_%s.png" % n)
    if not os.path.exists(cand):
        raise RuntimeError("missing screen " + n)
    im = Image.open(cand).convert("RGB")
    if im.size != (W, H):
        im = im.resize((W, H), Image.LANCZOS)
    dst = os.path.join(FINAL, "out_%s.png" % n)
    im.save(dst)
    final_files.append(dst)
    print("%s <- %s (%s)" % (n, os.path.basename(cand), im.size), flush=True)

# 拼长图
long_img = Image.new("RGB", (W, H * 9), "white")
for i, p in enumerate(final_files):
    long_img.paste(Image.open(p), (0, i * H))
long_path = os.path.join(OUT, "LBR稳态塑型发泥_长图.png")
long_img.save(long_path)
print("LONG", long_path, long_img.size, flush=True)

# 缩略预览
thumb = long_img.copy()
thumb.thumbnail((360, 4860))
thumb.save(os.path.join(OUT, "LBR稳态塑型发泥_缩略预览.png"))

# 图层源覆盖（s1-s7 用 v3，s8/s9 保持）
src_dir = os.path.join(PROJ, "layer_sources")
for p in final_files:
    shutil.copy2(p, os.path.join(src_dir, os.path.basename(p)))

# 组装 PSD
psd_path = os.path.join(OUT, "LBR稳态塑型发泥_分层.psd")
preview = os.path.join(OUT, "LBR稳态塑型发泥_预览.png")
r = subprocess.run([sys.executable, SKILL_SCRIPT, "assemble",
                    "--manifest", os.path.join(PROJ, "manifest.json"),
                    "--output", psd_path, "--preview", preview],
                   cwd=PROJ, capture_output=True, text=True, encoding="utf-8", errors="ignore")
print("ASSEMBLE rc=", r.returncode, flush=True)
print((r.stdout or "")[-800:], flush=True)
if r.returncode != 0:
    print((r.stderr or "")[-800:], flush=True)
    sys.exit(1)

psd = PSDImage.open(psd_path)
print("PSD OK", psd.width, psd.height, "layers:", len(psd), flush=True)
for l in psd:
    print("  -", l.name, l.bbox, flush=True)
