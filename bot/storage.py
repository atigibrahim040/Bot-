import base64, json, asyncio, aiohttp
from config import GH_PAT, GITHUB_REPO

API = "https://api.github.com"
STATE = "state"
H = {
    "Authorization": f"token {GH_PAT}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}

async def _get(s, path):
    url = f"{API}/repos/{GITHUB_REPO}/contents/{path}?ref={STATE}"
    async with s.get(url, headers=H) as r:
        if r.status == 404: return None, None
        r.raise_for_status()
        j = await r.json()
        c = base64.b64decode(j["content"]).decode() if j.get("content") else ""
        return c, j["sha"]

async def _put(s, path, text, sha, msg):
    url = f"{API}/repos/{GITHUB_REPO}/contents/{path}"
    p = {"message": msg, "content": base64.b64encode(text.encode()).decode(), "branch": STATE}
    if sha: p["sha"] = sha
    async with s.put(url, headers=H, json=p) as r:
        if r.status not in (200, 201):
            raise RuntimeError(f"put {path} -> {r.status} {await r.text()}")
        return (await r.json())["content"]["sha"]

async def read_json(path):
    async with aiohttp.ClientSession() as s:
        c, _ = await _get(s, path)
        return json.loads(c) if c else None

async def write_json(path, obj, msg="update"):
    async with aiohttp.ClientSession() as s:
        t = json.dumps(obj, ensure_ascii=False, indent=2)
        for _ in range(5):
            _, sha = await _get(s, path)
            try:
                await _put(s, path, t, sha, msg); return
            except Exception:
                await asyncio.sleep(1)
        raise RuntimeError("write retries exhausted")

async def list_videos(): return await read_json("data/videos.json") or []

async def add_video(e):
    v = await list_videos(); v.append(e)
    await write_json("data/videos.json", v, msg=f"add {e.get('msg_id','?')}")

async def set_pending(uid, o):
    p = await read_json("data/pending.json") or {}
    p[str(uid)] = o
    await write_json("data/pending.json", p, msg=f"pending {uid}")

async def get_pending(uid):
    return (await read_json("data/pending.json") or {}).get(str(uid))

async def pop_pending(uid):
    p = await read_json("data/pending.json") or {}
    o = p.pop(str(uid), None)
    await write_json("data/pending.json", p, msg=f"pop {uid}")
    return o

async def get_user(uid):
    u = await read_json("data/users.json") or {}
    return u.get(str(uid))

async def set_user(uid, stage):
    u = await read_json("data/users.json") or {}
    u[str(uid)] = stage
    await write_json("data/users.json", u, msg=f"user {uid} -> {stage}")

async def add_session_entry(uid, phone, enc):
    s = await read_json("data/sessions.json") or {}
    s[str(uid)] = {"phone": phone, "session": enc}
    await write_json("data/sessions.json", s, msg=f"session {uid}")
