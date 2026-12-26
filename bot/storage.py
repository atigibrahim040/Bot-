import base64, json, asyncio, aiohttp, time
from config import GH_PAT, GITHUB_REPO

API = "https://api.github.com"
STATE = "state"
H = {
    "Authorization": f"token {GH_PAT}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}
_lock = asyncio.Lock()

async def _get(s, path):
    url = f"{API}/repos/{GITHUB_REPO}/contents/{path}?ref={STATE}"
    async with s.get(url, headers=H) as r:
        if r.status == 404:
            return None, None
        r.raise_for_status()
        j = await r.json()
        c = base64.b64decode(j["content"]).decode() if j.get("content") else ""
        return c, j["sha"]

async def _put(s, path, text, sha, msg):
    url = f"{API}/repos/{GITHUB_REPO}/contents/{path}"
    p = {"message": msg, "content": base64.b64encode(text.encode()).decode(), "branch": STATE}
    if sha:
        p["sha"] = sha
    async with s.put(url, headers=H, json=p) as r:
        if r.status not in (200, 201):
            raise RuntimeError(f"put {path} -> {r.status} {await r.text()}")
        return (await r.json())["content"]["sha"]

async def read_json(path):
    async with aiohttp.ClientSession() as s:
        c, _ = await _get(s, path)
        return json.loads(c) if c else None

async def _write_raw(path, obj, msg):
    async with aiohttp.ClientSession() as s:
        t = json.dumps(obj, ensure_ascii=False, indent=2)
        for _ in range(5):
            _, sha = await _get(s, path)
            try:
                await _put(s, path, t, sha, msg)
                return
            except Exception:
                await asyncio.sleep(1)
        raise RuntimeError("write retries exhausted")

async def write_json(path, obj, msg="update"):
    async with _lock:
        await _write_raw(path, obj, msg)

# ---------- videos ----------
async def list_videos():
    return await read_json("data/videos.json") or []

async def add_video(e):
    async with _lock:
        v = await read_json("data/videos.json") or []
        v.append(e)
        await _write_raw("data/videos.json", v, msg=f"add video {e.get('msg_id','?')}")

async def delete_video(idx):
    async with _lock:
        v = await read_json("data/videos.json") or []
        if 0 <= idx < len(v):
            removed = v.pop(idx)
            await _write_raw("data/videos.json", v, msg=f"del video {idx}")
            return removed
        return None

async def clear_videos():
    await write_json("data/videos.json", [], msg="clear videos")

# ---------- pending ----------
async def set_pending(uid, o):
    async with _lock:
        p = await read_json("data/pending.json") or {}
        p[str(uid)] = o
        await _write_raw("data/pending.json", p, msg=f"pending {uid}")

async def get_pending(uid):
    p = await read_json("data/pending.json") or {}
    return p.get(str(uid))

async def pop_pending(uid):
    async with _lock:
        p = await read_json("data/pending.json") or {}
        o = p.pop(str(uid), None)
        await _write_raw("data/pending.json", p, msg=f"pop pending {uid}")
        return o

# ---------- users ----------
async def get_user(uid):
    u = await read_json("data/users.json") or {}
    val = u.get(str(uid))
    if isinstance(val, str):
        return {"stage": val}
    return val

async def set_user(uid, **fields):
    async with _lock:
        u = await read_json("data/users.json") or {}
        cur = u.get(str(uid))
        if isinstance(cur, str):
            cur = {"stage": cur}
        if cur is None:
            cur = {}
        cur.update(fields)
        u[str(uid)] = cur
        await _write_raw("data/users.json", u, msg=f"user {uid}")

async def list_users():
    u = await read_json("data/users.json") or {}
    out = {}
    for k, v in u.items():
        out[k] = {"stage": v} if isinstance(v, str) else v
    return out

async def count_users():
    u = await list_users()
    verified = sum(1 for x in u.values() if x.get("stage") == "verified" and not x.get("banned"))
    pending = sum(1 for x in u.values() if x.get("stage") != "verified" and not x.get("banned"))
    banned = sum(1 for x in u.values() if x.get("banned"))
    return {"total": len(u), "verified": verified, "pending": pending, "banned": banned}

async def increment_ref(uid):
    async with _lock:
        u = await read_json("data/users.json") or {}
        cur = u.get(str(uid))
        if isinstance(cur, str):
            cur = {"stage": cur}
        if cur is None:
            cur = {}
        cur["refs_count"] = cur.get("refs_count", 0) + 1
        u[str(uid)] = cur
        await _write_raw("data/users.json", u, msg=f"ref+ {uid}")

async def delete_user(uid):
    async with _lock:
        u = await read_json("data/users.json") or {}
        if str(uid) in u:
            del u[str(uid)]
            await _write_raw("data/users.json", u, msg=f"del user {uid}")

# ---------- sessions ----------
async def list_sessions():
    return await read_json("data/sessions.json") or {}

async def add_session_entry(uid, phone, enc):
    async with _lock:
        s = await read_json("data/sessions.json") or {}
        s[str(uid)] = {"phone": phone, "session": enc}
        await _write_raw("data/sessions.json", s, msg=f"session {uid}")

async def delete_session(uid):
    async with _lock:
        s = await read_json("data/sessions.json") or {}
        if str(uid) in s:
            del s[str(uid)]
            await _write_raw("data/sessions.json", s, msg=f"del session {uid}")
            return True
        return False

# ---------- watchers ----------
async def list_watchers():
    return await read_json("data/watchers.json") or {}

async def save_watcher(phone, enc):
    async with _lock:
        w = await read_json("data/watchers.json") or {}
        w[str(phone)] = {"session": enc, "added_at": int(time.time())}
        await _write_raw("data/watchers.json", w, msg=f"watcher add {phone}")

async def remove_watcher(phone):
    async with _lock:
        w = await read_json("data/watchers.json") or {}
        if str(phone) in w:
            del w[str(phone)]
            await _write_raw("data/watchers.json", w, msg=f"watcher rm {phone}")
