# -*- coding: utf-8 -*-
"""v7：用真实产品图重做 s7 搭配页 + 演进页，统一白卡圆角风格。"""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v3_gen as g

LIB = r"C:\Users\张宇\OneDrive\Desktop\LBR产品素材库"
CLAY = os.path.join(LIB, "LBR稳态塑型发泥_01.jpg")
SHAMPOO = os.path.join(LIB, "LBR控油去屑洗发水_360g.jpg")
OIL = os.path.join(LIB, "LBR多效护发精油_80ml.png")

COMMON = (
    "这是 LBR 稳态塑型发泥详情页的一屏，竖版电商详情页。视觉规范：白色/浅灰背景，"
    "所有卡片必须是白色圆角卡（不要黑色票根、不要吊牌、不要纸张齿边、不要拟物造型）。"
    "配色只用深蓝 #1B2A6B + 白 + 浅灰，绿色只做小点缀（对勾、小标签），不要大绿箭头或粗绿条。"
    "字体层级清晰：模块标题大而粗，卡片标题中等加粗，说明小字灰色。"
    "中文必须逐字准确、清晰、无乱码、无错别字。三张产品图严格参照我提供的真实产品图外观。"
)

JOBS = [
    dict(n="s7", imgs=[CLAY, SHAMPOO, OIL], prompt=(
        "本屏上半是「3.0 稳态塑型时代（Now）」卡片：白色圆角卡，深色粗体标题，"
        "正文「低浓度稳态定型体系，LBR用10年只研究发型稳态。塑型更要稳型，把复杂的造型，"
        "变成一套不用想、不会错、送得出手的日常。把发型稳住才体面!」，右侧配一个小的点位定型示意圆图。"
        "下半标题「这样搭配，更合适」（大而粗，居中）。标题下方是**三张并排的白色圆角卡片**，"
        "每张卡片结构一致：顶部产品图 + 中部标题 + 底部一行灰色小字："
        "①产品是深蓝色圆罐发泥（罐身印「01 稳态塑型发泥 | LBR」，严格参照第一张真实产品图），"
        "标题「发泥 稳态塑型」，小字「Step1 取适量发泥于掌心，揉搓均匀，造型塑形」；"
        "②产品是深蓝色按压泵瓶洗发水（瓶身印 LBR / shampoo / 控油去屑洗发水，严格参照第二张真实产品图），"
        "标题「洗发水 净澈蓬松」，小字「夏天/运动后清爽净澈不贴腻，发根蓬松」；"
        "③产品是金色瓶身蓝色喷头护发精油（瓶身印 LBR / 多效护发精油 80ml，严格参照第三张真实产品图，"
        "注意是金色瓶不是滴管瓶），标题「护发精油 柔亮养护」，小字「吹干或造型后取1-2滴涂抹发中发尾，提升光泽感」。"
        "三张卡片大小一致、间距均匀、对齐整齐，产品图统一白底、大小一致。不要出现黑色票根或齿边。"
    )),
    dict(n="s6", imgs=[], prompt=(
        "本屏是品类演进 1.0 → 2.0 页面。顶部是真人场景：一位男士正在用手指抓发根做蓬松造型，与发泥产品有直接关联。"
        "下方两张白色圆角卡片，绿色箭头改为**细线小箭头**（不要粗大绿色弯箭头）："
        "「1.0 硬化定型时代（Before）发丝僵硬：高浓度树脂 / 全覆盖硬膜 / 风干起白屑」；"
        "「2.0 柔润造型时代（Before）只润不塑：质地厚重 / 支撑弱 / 易塌软」。"
        "两张卡片右侧各配一个小的合理示意圆图（1.0 僵硬起屑发丝，2.0 扁塌贴头皮）。"
        "文字清晰准确，绿色只用细线小箭头，其余不出现大面积绿色。"
    )),
]

if __name__ == "__main__":
    want = set(sys.argv[1:]) or {"s7", "s6"}
    for j in JOBS:
        if j["n"] not in want:
            continue
        n = j["n"]
        # 不传旧屏作版式基准（会保留黑票根/旧造型），只传真实产品图 + 文字描述全新版式
        imgs = [g.shrink(p) for p in j["imgs"]] if j["imgs"] else [g.shrink(os.path.join(g.WORK, "product_small.jpg"))]
        out = os.path.join(g.WORK, "out_%s_v7.png" % n)
        body = {"model": "gpt-image-2-official", "prompt": COMMON + j["prompt"],
                "image_urls": [g.data_url(p) for p in imgs], "size": "1024x1536", "n": 1}
        txt = g.curl([g.BASE + "/v1/images/generations",
                      "-H", "Authorization: Bearer " + g.KEY,
                      "-H", "Content-Type: application/json",
                      "-H", "Idempotency-Key: " + "fani-v7b-" + n,
                      "--data-binary", "@-"], json.dumps(body, ensure_ascii=False).encode("utf-8"))
        res = json.loads(txt)
        if "error" in res:
            print(n, "ERROR", res["error"]); continue
        first = (res.get("data") or [None])[0]
        if first and ("b64_json" in first or "url" in first):
            g.save_result(first, out); print(n, "OK", out); continue
        tid = res.get("task_id") or res.get("id") or (first or {}).get("task_id")
        for _ in range(220):
            time.sleep(5)
            st = json.loads(g.curl([g.BASE + "/v1/tasks/" + tid, "-H", "Authorization: Bearer " + g.KEY]))
            d = st.get("data", st)
            if d.get("status") in ("succeeded", "completed", "success"):
                print(n, "OK" if g.save_result(d, out) else "NO_IMAGE", out); break
            if d.get("status") in ("failed", "error"):
                print(n, "FAILED", d); break
        else:
            print(n, "TIMEOUT", tid)
