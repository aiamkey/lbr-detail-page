# APIMart 生图接口用法（gpt-image 系列）

## 关键事实
- 走 `mcp__apimart__generate_image`（图生图）或直连 `POST {BASE}/v1/images/generations`
- **异步**：提交返回 `task_id`，需轮询 `GET /v1/tasks/{task_id}` 到 `succeeded` 再取图
- **计费**：每次生成消耗额度，批量前告知用户
- **image_urls 只接受 `http/https` URL 或 `data:image/...;base64,...`**，不接受本地路径
- Python `urllib` 直连会被 Cloudflare 拦（403 code 1010），**须用 curl 并带浏览器 User-Agent**
- 结果字段可能是 `data[0].b64_json` / `data[0].url`，或嵌套 `images[].url[]`

## 环境
API key 与 base 在 `CODEBUDDY_MCP_CONFIG` 环境变量的 `mcpServers.apimart.env` 里
（`APIMART_API_KEY`、`APIMART_BASE_URL`，如 https://apib.ai）。**不要把 key 打印/提交到任何公开处。**

## 推荐模型
- `gpt-image-2-official`（用户指定 gpt 系列）：图生图、中文文字渲染准确度高
- 备选：`gpt-image-2.6-*`、`flux-kontext-*`（中文较弱）

## 脚本
用 `scripts/apimart_gen.py`：
- `submit(job)`：提交一屏，返回 task_id
- `poll(tasks)`：轮询全部任务并下载 PNG
- 任务定义：`{ref, product, prompt, out, idem, size}`
- `idem`（幂等键）每个逻辑任务固定，重试复用同一键避免重复扣费

## 轮询参数
间隔 4-6s，超时 600-900s。状态：`pending/processing → succeeded/failed`。

## 尺寸
`size: "1024x1536"` 对应参考屏（1150×~1500 缩到 1024 宽）。
