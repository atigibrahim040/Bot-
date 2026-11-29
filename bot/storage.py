import os, json, base64, aiohttp, asyncio
from config import GITHUB_TOKEN, GITHUB_REPO, DATA_DIR

API = "https://api.github.com"
HEADERS = {
    "Authorization": f"token {GITHUB_TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}

# ---------- ملفات الحالة على GitHub (data/*.json) ----------
async def _get(session, path):
    url = f"{API}/repos/{GITHUB_REPO}/contents/{path}"
    async with session.get(url, headers=HEADERS) as r:
        if r.status == 404:
            return None, None
        r.raise_for_status()
        j = await r.json()
        content = base64.b64decode(j["content"]).decode() if j.get("content") else ""
        return content, j["sha"]

async def _put(session, path, text, sha=None, msg="update"):
    url = f"{API}/repos/{GITHUB_REPO}/contents/{path}"
    payload = {
        "message": msg,
        "content": base64.b64encode(text.encode()).decode(),
        "branch": "main",
    }
    if sha:
        payload["sha"] = sha
    async with session.put(url, headers=HEADERS, json=payload) as r:
        if r.status not in (200, 201):
            raise RuntimeError(f"gh put {path} -> {r.status} {await r.text()}")
        return (await r.json())["content"]["sha"]

async def read_json(path):
    async with aiohttp.ClientSession() as s:
        content, _ = await _get(s, path)
        return json.loads(content) if content else None

async def write_json(path, obj, msg="update"):
    async with aiohttp.ClientSession() as s:
        text = json.dumps(obj, ensure_ascii=False, indent=2)
        for _ in range(3):
            _, sha = await _get(s, path)
            try:
                await _put(s, path, text, sha, msg)
                return
            except Exception:
                await asyncio.sleep(1)
        raise RuntimeError("write_json failed after retries")

# ---------- رفع الفيديو الفعلي إلى GitHub ----------
async def upload_video_bytes(name, data: bytes, caption: str = ""):
    path = f"data/videos/{name}"
    url = f"{API}/repos/{GITHUB_REPO}/contents/{path}"
    payload = {
        "message": f"upload {name}",
        "content": base64.b64encode(data).decode(),
        "branch": "main",
    }
    async with aiohttp.ClientSession() as s:
        async with s.put(url, headers=HEADERS, json=payload) as r:
            if r.status not in (200, 201):
                raise RuntimeError(f"upload {name} -> {r.status} {await r.text()}")
            j = await r.json()
            return j["content"]["download_url"]

# ---------- قائمة الفيديوهات ----------
VIDEOS_FILE = "data/videos.json"

async def list_videos():
    v = await read_json(VIDEOS_FILE)
    return v or []

async def add_video(entry):
    v = await read_json(VIDEOS_FILE) or []
    v.append(entry)
    await write_json(VIDEOS_FILE, v, msg=f"add video {entry['name']}")

async def set_pending(uid, obj):
    p = await read_json("data/pending.json") or {}
    p[str(uid)] = obj
    await write_json("data/pending.json", p, msg=f"pending {uid}")

async def get_pending(uid):
    p = await read_json("data/pending.json") or {}
    return p.get(str(uid))

async def pop_pending(uid):
    p = await read_json("data/pending.json") or {}
    obj = p.pop(str(uid), None)
    await write_json("data/pending.json", p, msg=f"pop pending {uid}")
    return obj
