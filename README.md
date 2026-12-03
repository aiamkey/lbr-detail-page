# LBR 详情页生成器（lbr-detail-page）

给 LBR「稳」系列电商产品生成**详情页长图 + 可编辑分层 PSD** 的 WorkBuddy / Claude Skill。

核心思路：**5 张品牌方定稿参考图 → 8 个屏，套版换内容**。版式不是重新设计，而是按编辑等级替换文字与图片。

![榜单开场](templates/reference/ref_01_榜单开场.jpg)

## 编辑等级（最重要）

| 等级 | 含义 | 用在 |
|---|---|---|
| **E0** | 一像素不动 | P1 榜单开场、P7 专利证书 |
| **E1** | 只换文字 | P4 推荐人群、P8 信息表 QA |
| **E2** | 换字 + 换图 | P5 品类演进、P6 吊牌搭配 |
| **E3** | 沿用设计语言重造 | P2 一张图读懂、P3 十年专研阵列 |

越级改动 = 返工。完整映射见 [`references/reference-map.md`](references/reference-map.md)。

## 八屏

| 屏 | 参考图 | 等级 | 交付方式 |
|---|---|---|---|
| P1 榜单开场 | `ref_01` | E0 | 原图改字（受众词 + 日期） |
| P2 一张图读懂 | `ref_02` | E3 | HTML/CSS 拼贴网格渲染 |
| P3 10 年专研阵列 | `ref_03` 上 | E3 | 花瓣找参考 → MCP 生图 |
| P4 推荐这些人用 | `ref_03` 下 | E1 | 沿用原图换文字 |
| P5 品类演进 | `ref_04` 上 | E2 | 沿用构造换文字 + 圆图 |
| P6 这样搭配 | `ref_04` 下 | E2 | 沿用吊牌构造换字 + 产品图 |
| P7 专利证书 | `ref_05` 上 | E0 | 原图，只换证书扫描件 |
| P8 信息表 + QA | `ref_05` 下 | E1 | HTML/CSS 换字 |

## 三条产出路线

| 路线 | 用在 | 为什么 |
|---|---|---|
| **原图改字** | P1 / P7 | AI 画不准 LBR 大字、奖项 logo、麦穗环 |
| **HTML/CSS 渲染** | P2 / P8 | N 张卡必然同规格、中文零错字 |
| **MCP 生图** | P3 主视觉 | 多瓶阵列无法用现有素材拼 |

## 目录

```
SKILL.md                      主流程（开工先读）
references/
  reference-map.md            5 图 → 8 屏映射 + 编辑等级 ★先读
  layout-spec.md              8 屏结构 + 文案槽位与字数区间
  tile-grid.md                P2 拼贴网格规格（重点难点）
  prompt-guide.md             MCP 生图规范 + 分屏提示词模板
  huaban-reference.md         花瓣找构图参考 → 喂生图
  text-swap.md                原图改字工艺
  locked-layouts.md           E0 冻结屏像素规格
  layout-rules.md             42 条红线
  apimart-usage.md            MCP 生图接口细节
scripts/
  render_tile_grid.py         P2 拼贴网格渲染器
  render_layout.py            通栏卡片渲染器（文字屏可用）
  apimart_gen.py              批量生图（直连备选）
  generate_screens.py         批量生图编排
  fix_layout.py               局部修补（裁空白、修箭头）
  assemble_delivery.py        拼长图 + 组装分层 PSD
templates/
  reference/                  5 张权威参考原图（1150 宽）
  locked/                     已定稿母版（发泥项目实测）
  tile-grid/                  P2 的 CSS + config 模板
```

## 快速开始

```bash
# P2 拼贴网格：改 config 直接出图
python scripts/render_tile_grid.py \
  --config templates/tile-grid/config.example.json \
  --outdir ./out

# 生图（MCP）
#   mcp__apimart__generate_image  model=gpt-image-2-official
#   input = { prompt, image_urls: [版式参考, 真实产品图, 构图参考], size, quality }
```

浏览器路径通过 `CHROME_PATH` 指定。Chromium 的 `--screenshot` **只认绝对路径**——给相对路径会写到它自己的安装目录里，这是踩过的坑。

## 几条硬规矩

1. 先看编辑等级，不越级
2. P1 / P7 一像素不动，只改字 / 证书
3. 用户认可过的屏取**最早被确认的版本**，不被新版覆盖
4. P2：两列底部必须齐平；深卡只 1 张且在右列；两张白卡不直接相邻
5. P6 必须吊牌票根式，不许白卡三连
6. 换字必须在字数区间内，不许改卡片尺寸去适配文字
7. 信息表纯文字，不出现产品图
8. 模块间距 ≤ 100px
9. AI 不写中文，文字一律后期叠
10. 生图必须同时给提示词 + 参考图，产品图不能放 `image_urls[0]`
11. 改字要量原字：字面高、中心坐标、字距、亮度曲线（渐变多为 gamma 1.5 的平顶曲线）
12. 演进箭头每两段之间只有一个完整箭头，跨屏断裂要擦掉两端重画

## 配套

- 找参考图：`huaban-image-finder`（花瓣，反爬需真浏览器）
- 出分层 PSD：`bggg-creator-image2psd`

## License

内部设计资产，仅供 LBR 品牌详情页生产使用。
