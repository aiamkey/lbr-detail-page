# APIMart 生图（MCP 调用）

## 首选：MCP 工具

```
mcp__apimart__generate_image
  model: "gpt-image-2-official"
  input:
    prompt:  "..."
    image_urls: [ "data:image/png;base64,...", ... ]
    size:   "1024x1536"
    quality: "high"
    n: 1
  idempotency_key: "项目-屏号-v1"      # 重试必须复用同一个
```

返回 `task_id` → 用 `mcp__apimart__get_task` 查一次，`should_poll` 为 true 才继续查。

**为什么优先 MCP**：MCP server 已处理鉴权、参数校验、任务轮询，不会踩 Cloudflare 403。直连 HTTP 只是备选。

## 关键事实

| 项 | 说明 |
|---|---|
| 模型 | `gpt-image-2-official`（用户指定 gpt 系列）；先用 `list_models` 确认可用 |
| 参考图格式 | `image_urls` 只接受 `http/https` 或 `data:image/...;base64,...`，**不接受本地路径** |
| 本地图怎么传 | 转 data URL，见 `prompt-guide.md`；不用图床 |
| 计费 | 每次生成消耗额度，批量前告知用户 |
| 幂等 | 每个逻辑任务固定一个 `idempotency_key`，重试复用，避免重复扣费 |
| 尺寸 | `1024x1536` 竖屏（对应参考屏 1150×~1500 缩到 1024） |

## 参数从哪来

不要凭记忆写参数，先查：

```
mcp__apimart__get_model_schema( model="gpt-image-2-official" )
```

返回的 `input_schema` 里 `image_urls` / `image_with_roles` / `mask_url` / `size` / `quality` / `n` 都是可用的。`model` 由 MCP server 自己注入，不要重复写在 `input` 里。

## 备选：脚本批量提交

`scripts/apimart_gen.py` 走直连，用于**一次提交十几屏**的场景（MCP 逐条调用较慢）。

- `submit(job)` → task_id；`poll(tasks)` → 轮询并下载
- 任务：`{ref, product, prompt, out, idem, size}`
- **坑**：Python `urllib` 直连会被 Cloudflare 拦（403 code 1010），脚本里必须用 `curl` + 浏览器 User-Agent
- 结果字段可能是 `data[0].b64_json` / `data[0].url`，或嵌套 `images[].url[]`，解析要兼容

API key 与 base 在 `CODEBUDDY_MCP_CONFIG` 的 `mcpServers.apimart.env`（`APIMART_API_KEY`、`APIMART_BASE_URL`）。**不要把 key 打印或提交到任何公开处。**

## 出图后

1. 用 `ViewImage` 检查：产品外观对不对、有没有 AI 编的文字、构图是否合参考
2. 不合格带着问题重生成（复用同一个 `idempotency_key` 会返回同一结果，**改了提示词就要换新 key**）
3. 存 `sX_vN.png`，不要覆盖已确认的版本
