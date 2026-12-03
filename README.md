# LBR 详情页生成器（lbr-detail-page）

给 LBR「稳」系列电商产品批量生成**详情页长图 + 可编辑分层 PSD** 的 WorkBuddy / Claude Skill。

核心思路是**同一套模板，只换产品和痛点**：模块顺序、深色榜单开场、卡片句式、品类演进叙事、背书写法全部固定，换一个产品只改文案与配图。

![榜单开场](templates/locked/s1_榜单开场.png)

## 能做什么

- 从产品名出发，搜真实信息 → 写「稳」框架文案 → 逐屏出图 → 拼长图 → 转分层 PSD
- 两条出图路线：
  - **路线 A｜AI 图生图**：主视觉、真人场景、氛围页（要"照片感"的屏）
  - **路线 B｜精确排版渲染**：卖点/功效页，HTML/CSS + Chromium 无头渲染，N 个卡片必然同规格、中文零错字、产品图用真实素材
- 四屏**已定稿母版**直接复用，不再重绘（见下）

## 锁定版式

这四屏的版式由品牌方拍板固定，母版图在 `templates/locked/`：

| 屏 | 母版 | 造型 |
|---|---|---|
| s1 榜单开场 | `s1_榜单开场.png` | 深色星空 + 地球弧线 + 超大 LBR + 三榜单 + 四奖项 |
| s6 品类演进 | `s6_品类演进.png` | 对镜实拍大图 + 1.0/2.0/3.0 三卡左右交替 + 绿箭头 |
| s7 这样搭配 | `s7_3.0与搭配.png` | 吊牌票根式三连 |
| s8 权威检测 | `s8_权威检测.png` | 证书叠放 + 三行「符合」 |

每个版式的「可变 / 不可变」字段、像素级规格（字面高、字距、渐变的 gamma 曲线）写在 [`references/locked-layouts.md`](references/locked-layouts.md)。

## 目录

```
SKILL.md                     主流程（六步）+ 17 条红线
references/
  layout-spec.md             9 个模块的结构与文案句式
  layout-rules.md            排版红线（评审意见沉淀）
  locked-layouts.md          四屏锁定版式的像素级规格
  prompt-guide.md            图生图提示词写法
  apimart-usage.md           APIMart 异步接口用法
scripts/
  apimart_gen.py             提交生图任务（curl + 浏览器 UA，绕 Cloudflare）
  generate_screens.py        批量逐屏生成
  render_layout.py           路线 B：HTML/CSS 排版渲染
  fix_layout.py              局部修补（裁空白、修箭头）
  assemble_delivery.py       拼长图 + 组装分层 PSD
templates/
  layout/                    路线 B 的 CSS 模板与 config 示例
  locked/                    四屏定稿母版
```

## 快速开始

```bash
# 路线 B：精确排版（卖点/功效页）
python scripts/render_layout.py --config config.json --outdir ./out

# 路线 A：图生图（需要 APIMART_API_KEY）
export APIMART_API_KEY=sk-xxx
python scripts/apimart_gen.py --prompt-file prompts/s3.txt --ref s3_base.png --out out/s3.png
```

浏览器路径通过 `CHROME_PATH` 指定。Chromium 的 `--screenshot` **只认绝对路径**——给相对路径会写到它自己的安装目录里，这是踩过的坑。

## 几条硬规矩

1. 锁定版式不得重绘，只换可变字段
2. 拼接时逐屏核对清单，用户认可过的屏取**最早被确认的版本**，不要被后来的新版覆盖
3. 首页能拿到品牌方原图就直接原图改字，别让 AI 重画（LBR 大字、奖项 logo、麦穗环 AI 画不准）
4. 改字要量原字：字面高、中心坐标、字距、亮度曲线（渐变多为 gamma 1.5 的平顶曲线，线性会偏暗）
5. 演进箭头全流程只有一个完整箭头，跨屏断裂要擦掉两端重画

## License

内部设计资产，仅供 LBR 品牌详情页生产使用。
