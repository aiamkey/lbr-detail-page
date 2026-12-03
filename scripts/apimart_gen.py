# -*- coding: utf-8 -*-
"""APIMart gpt-image 异步图生图：提交 + 轮询 + 下载。

用法（在含本脚本的目录或被 import）：
    from apimart_gen import submit, poll, data_url

    tasks = [
        {"ref": "screen1.jpg", "product": "product.jpg",
         "prompt": "...", "out": "out_s1.png", "idem": "proj-s1-v1", "size": "1024x1536"},
    ]
    for t in tasks:
        t["task_id"] = submit(t)
    poll(tasks)   # 轮询并把结果写到各自的 out

环境：从 CODEBUDDY_MCP_CONFIG 读取 apimart 的 APIMART_API_KEY / APIMART_BASE_URL。
注意：urllib 会被 Cloudflare 拦（403/1010），本脚本统一用 curl + 浏览器 UA。
"""
import os, json, base64, subprocess, time

CFG = json.loads(os.environ["CODEBUDDY_MCP_CONFIG"])
_A = CFG["mcpServers"]["apimart"]
KEY = _A["env"]["APIMART_API_KEY"]
BASE = _A["env"].get("APIMART_BASE_URL", "https://apib.ai").rstrip("/")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
MODEL = "gpt-image-2-official"


def data_url(path):
    ext = os.path.splitext(path)[1].lower().lstrip(".")
    mime = "jpeg" if ext in ("jpg", "jpeg") else ext
    with open(path, "rb") as f:
        return "data:image/%s;base64,%s" % (mime, base64.b64encode(f.read()).decode())


def _curl(args, input_bytes=None, timeout=300):
    cmd = ["curl", "-sS", "-m", str(timeout), "-A", UA] + args
    p = subprocess.run(cmd, input=input_bytes, capture_output=True)
    if p.returncode != 0:
        raise RuntimeError("curl fail: " + p.stderr.decode("utf-8", "ignore")[:400])
    return p.stdout.decode("utf-8", "ignore")


def _save(item, out):
    if isinstance(item, dict):
        if "b64_json" in item:
            with open(out, "wb") as f:
                f.write(base64.b64decode(item["b64_json"]))
            print("OK", os.path.basename(out), os.path.getsize(out), flush=True)
            return True
        url = item.get("url")
        if isinstance(url, list):
            url = url[0] if url else None
        if not url and isinstance(item.get("images"), list) and item["images"]:
            return _save(item["images"][0], out)
        if url:
            p = subprocess.run(["curl", "-sS", "-m", "180", "-L", "-A", UA, url, "-o", out],
                               capture_output=True)
            if p.returncode == 0 and os.path.getsize(out) > 1000:
                print("OK", os.path.basename(out), os.path.getsize(out), flush=True)
                return True
    return False


def submit(task):
    """提交一屏生成，返回 task_id（失败打印并返回 None）。"""
    images = [data_url(task["ref"])]
    if task.get("product"):
        images.append(data_url(task["product"]))
    for extra in task.get("extra_images", []):
        images.append(data_url(extra))
    body = {"model": task.get("model", MODEL), "prompt": task["prompt"],
            "image_urls": images, "size": task.get("size", "1024x1536"), "n": 1}
    txt = _curl([BASE + "/v1/images/generations",
                 "-H", "Authorization: Bearer " + KEY,
                 "-H", "Content-Type: application/json",
                 "-H", "Idempotency-Key: " + task["idem"],
                 "--data-binary", "@-"],
                json.dumps(body, ensure_ascii=False).encode("utf-8"))
    res = json.loads(txt)
    if "error" in res:
        print("SUBMIT_ERR", task.get("out"), json.dumps(res["error"], ensure_ascii=False)[:400])
        return None
    first = (res.get("data") or [None])[0]
    if first and ("b64_json" in first or "url" in first):   # 同步返回
        _save(first, task["out"])
        return None
    tid = res.get("task_id") or res.get("id") or (first or {}).get("task_id")
    print("TASK", task.get("out"), tid, flush=True)
    return tid


def poll(tasks, timeout=900, interval=6):
    """轮询所有带 task_id 的任务，把结果下载到各自 out。"""
    pending = [t for t in tasks if t.get("task_id")]
    start = time.time()
    while pending and time.time() - start < timeout:
        for t in list(pending):
            if os.path.exists(t["out"]) and os.path.getsize(t["out"]) > 1000:
                pending.remove(t)
                continue
            try:
                st = json.loads(_curl([BASE + "/v1/tasks/" + t["task_id"],
                                       "-H", "Authorization: Bearer " + KEY]))
            except Exception as e:
                print("POLL_ERR", t.get("out"), e, flush=True)
                continue
            d = st.get("data", st)
            status = d.get("status")
            if status in ("succeeded", "completed", "success"):
                items = d.get("data") or d.get("result") or d.get("images") or []
                if isinstance(items, dict):
                    items = [items]
                if not (items and _save(items[0], t["out"])):
                    print("NOIMG", t.get("out"), json.dumps(d, ensure_ascii=False)[:400])
                pending.remove(t)
            elif status in ("failed", "error", "cancelled"):
                print("FAILED", t.get("out"), json.dumps(d, ensure_ascii=False)[:400])
                pending.remove(t)
            else:
                print("WAIT", t.get("out"), status, d.get("progress"), flush=True)
        if pending:
            time.sleep(interval)
    print("DONE. remaining:", [t.get("out") for t in pending])


if __name__ == "__main__":
    # 从命令行读一个 tasks.json：[{"ref","product","prompt","out","idem","size"?}, ...]
    task_file = os.environ.get("APIMART_TASKS", "tasks.json")
    jobs = json.load(open(task_file, encoding="utf-8"))
    for t in jobs:
        t["task_id"] = submit(t)
    poll(jobs)
