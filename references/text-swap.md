# 换字工艺（E0/E1 屏改文案的正确做法）

> 用于 P1 这类「原图只有几个字要换」的屏。目标是**看不出改过**，不是"重新排一遍字"。
> 发泥项目里「油皮」→「型男」就是这么做的，实测替换字平均亮度 184.7/187.5，原字 183~186，肉眼无缝。

## 一、四步法

### 1. 量原字（不量准，后面全错）

对目标字逐一测三件事：

```python
# 字面 bbox（用亮度阈值分离笔画）
m = (L[:, x0:x1] > 110)          # L = 图像亮度
rows = np.where(m.any(axis=1))[0]
cols = np.where(m.any(axis=0))[0]
# → 得到 (左, 上, 右, 下)，算出字面宽高与中心坐标
```

还要测：
- **字距**：相邻两字的中心 x 差值
- **基线**：所有字的 `下边界` 是否一致
- **亮度曲线**：逐行取笔画像素的平均亮度，看是线性还是平顶

LBR 榜单标题的实测：字面高 **86px@1150**，中心 y **209.5**，字距 ≈ 88~90，渐变是**平顶式**（上部 40% 都是 255，之后才下降），用 `gamma 1.5` 拟合。

### 2. 抹平背景（最容易翻车）

**不要**用紧贴字形的左右列做插值 —— 那几列已被抗锯齿污染，填出来是一圈灰雾。

正确做法：取**远端干净列**的行中值，做水平线性插值。

```python
left_bg  = np.median(a[:, 20:90],   axis=1)   # 远离字形的干净列
right_bg = np.median(a[:, 1060:1130], axis=1)
xs = np.arange(X0, X1 + 1)
t  = (xs - X0) / (X1 - X0)
for y in range(Y0, Y1 + 1):
    a[y, X0:X1+1] = left_bg[y][None,:]*(1-t[:,None]) + right_bg[y][None,:]*t[:,None]
```

抹平区域要比原字 bbox **外扩 6~10px**，把抗锯齿边缘一起盖掉。

### 3. 渲染新字

```python
f = ImageFont.truetype("C:/Windows/Fonts/NotoSansSC-VF.ttf", 200)
f.set_variation_by_axes([900])                      # 特粗
canvas = Image.new("L", (360, 360), 0)
ImageDraw.Draw(canvas).text((180, 184), ch, font=f, fill=255,
                            anchor="mm", stroke_width=3, stroke_fill=255)  # 描边补重
g = canvas.crop(canvas.getbbox()).resize((w, h), Image.LANCZOS)
```

- `stroke_width` 用来补足字重，中文字体 900 也比设计稿细
- 渲染后 **resize 到测出的字面尺寸**，不要用 font size 直接凑
- 渐变：

```python
yy = (np.linspace(0, 1, h) ** 1.5)[:, None, None]   # gamma 1.5
rgb = TOP*(1-yy) + BOT*yy                            # TOP 255 → BOT 122
```

### 4. 贴回 + 验收

按**原字框中心**贴，不要按左边界（字宽不同会累积偏移）。

验收三条：
- 替换字与原字**平均亮度差 < 5**
- 笔画像素量差 < 10%
- 放大 1:1 看背景无灰雾、无接缝、字距均匀

## 二、常见坑

| 坑 | 表现 | 原因 / 对策 |
|---|---|---|
| 背景灰雾 | 字周围一圈脏 | 用了邻近列取背景 → 改远端列 |
| 改完偏暗 | 新字比原字灰 | 用了线性渐变 → 改 gamma 1.5 平顶曲线 |
| 字偏细 | 笔画比邻居瘦 | 没加 stroke → 加 2~3px 描边 |
| 字偏胖 | 笔画糊在一起 | stroke 过大或 resize 拉伸 → 降到 1~2px |
| 字距不均 | 两个字挤在一起 | 按左边界对齐 → 改按中心对齐 |
| 新字位置偏下 | 视觉重心掉 | 中心 y 用了 bbox 中心，但汉字视觉重心偏上 → 上移 1~2px |

## 三、Windows 可用中文字体（特粗）

| 字体 | 路径 | 特点 |
|---|---|---|
| Noto Sans SC VF | `C:/Windows/Fonts/NotoSansSC-VF.ttf` | 可变字重，`set_variation_by_axes([900])` 得特粗，**首选** |
| Alibaba PuHuiTi Bold | `C:/Windows/Fonts/Alibaba-PuHuiTi-Bold.otf` | 阿里普惠，字形方正 |
| 等线 Bold | `C:/Windows/Fonts/Dengb.ttf` | 备选 |
| 微软雅黑 Bold | `C:/Windows/Fonts/msyhbd.ttc` | 圆润，不太像设计稿 |

先用候选字体各渲一个「型男」拼成对比图，挑最像的再动手——不要凭感觉选。

## 四、批量改多个字的顺序

1. 先抹平**所有**要改的区域（一次性把背景处理干净）
2. 再统一渲染、统一贴
3. 最后整体加一次柔光（对高亮区域 GaussianBlur 后叠加 20~30 的增量），让边缘辉光与原图一致

不要一边抹一边贴，容易出现半截接缝。
