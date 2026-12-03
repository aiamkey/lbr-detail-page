# -*- coding: utf-8 -*-
"""局部返工工具：裁空白、擦除产品图、修跨屏断裂箭头。不重新生图。

用法示例：
  python fix_layout.py trim     --in a.png --out b.png --top 80 --bottom 120
  python fix_layout.py erase    --in a.png --out b.png --box 330,1300,665,1536 --fill 254,254,254
  python fix_layout.py arrow    --in a.png --out b.png --x1 168 --y1 1410 --x2 196 --y2 1498
  python fix_layout.py greenbox --in a.png --box 150,56,222,65 --fill 238,238,238

配合 assemble_delivery.py 使用：裁屏后按各屏实际高度重拼长图、重算 manifest 的 y。
"""
import argparse
from PIL import Image, ImageDraw


def load(path):
    return Image.open(path).convert("RGB")


def save(im, path):
    im.save(path)
    print("saved", path, im.size)


def cmd_trim(a):
    im = load(a.input)
    w, h = im.size
    top, bottom = a.top, a.bottom
    out = im.crop((0, top, w, h - bottom))
    save(out, a.output)


def cmd_erase(a):
    im = load(a.input)
    box = tuple(int(v) for v in a.box.split(","))
    fill = tuple(int(v) for v in a.fill.split(","))
    ImageDraw.Draw(im).rectangle(box, fill=fill)
    save(im, a.output)


def cmd_greenbox(a):
    """擦掉残留绿色：先扫描绿色像素范围，再用指定底色覆盖。"""
    im = load(a.input)
    box = tuple(int(v) for v in a.box.split(",")) if a.box else None
    if box is None:
        xs, ys = [], []
        for y in range(im.height):
            for x in range(im.width):
                r, g, b = im.getpixel((x, y))
                if g > 100 and g - r > 40 and g - b > 30:
                    xs.append(x); ys.append(y)
        if not xs:
            print("no green pixels found")
            return
        box = (min(xs) - 4, min(ys) - 4, max(xs) + 4, max(ys) + 4)
        print("green bbox", box)
    fill = tuple(int(v) for v in a.fill.split(","))
    ImageDraw.Draw(im).rectangle(box, fill=fill)
    save(im, a.output)


def cmd_arrow(a):
    """在指定屏内画一个完整弯曲绿色箭头（用于替换跨屏断裂的箭头）。"""
    im = load(a.input)
    d = ImageDraw.Draw(im)
    color = tuple(int(v) for v in a.color.split(","))
    x1, y1, x2, y2 = a.x1, a.y1, a.x2, a.y2
    pts = []
    for i in range(60):
        t = i / 59
        pts.append((x1 + (x2 - x1) * t * t, y1 + (y2 - y1) * t))
    d.line(pts, fill=color, width=a.width, joint="curve")
    # 箭头头部（朝右下）
    d.polygon([(x2 - 2, y2 - 8), (x2 - 20, y2 - 14),
               (x2 + 3, y2 + 10), (x2 + 18, y2 - 12)], fill=color)
    save(im, a.output)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    q = sub.add_parser("trim", help="裁掉顶部/底部空白")
    q.add_argument("--in", dest="input", required=True); q.add_argument("--out", dest="output", required=True)
    q.add_argument("--top", type=int, default=0); q.add_argument("--bottom", type=int, default=0)
    q.set_defaults(fn=cmd_trim)

    q = sub.add_parser("erase", help="用纯色矩形擦除区域")
    q.add_argument("--in", dest="input", required=True); q.add_argument("--out", dest="output", required=True)
    q.add_argument("--box", required=True, help="x1,y1,x2,y2"); q.add_argument("--fill", default="254,254,254")
    q.set_defaults(fn=cmd_erase)

    q = sub.add_parser("greenbox", help="擦掉残留绿色像素（可自动定位）")
    q.add_argument("--in", dest="input", required=True); q.add_argument("--out", dest="output", required=True)
    q.add_argument("--box", default=None); q.add_argument("--fill", default="238,238,238")
    q.set_defaults(fn=cmd_greenbox)

    q = sub.add_parser("arrow", help="画完整绿色箭头")
    q.add_argument("--in", dest="input", required=True); q.add_argument("--out", dest="output", required=True)
    q.add_argument("--x1", type=int, required=True); q.add_argument("--y1", type=int, required=True)
    q.add_argument("--x2", type=int, required=True); q.add_argument("--y2", type=int, required=True)
    q.add_argument("--color", default="0,176,80"); q.add_argument("--width", type=int, default=11)
    q.set_defaults(fn=cmd_arrow)

    args = p.parse_args()
    args.fn(args)
