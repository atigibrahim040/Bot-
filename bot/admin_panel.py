import asyncio, logging
from telethon import events, Button
from telethon.tl import types
import storage, watchers
from config import ADMIN_ID, BOT_USERNAME

log = logging.getLogger("admin")

def _btn(text, data):
    return types.KeyboardButtonCallback(text=text, data=data.encode())

def _row(*btns):
    return types.KeyboardButtonRow(buttons=list(btns))

def _kb(rows):
    return types.ReplyInlineMarkup(rows=[_row(*r) for r in rows])

async def _stats_kb():
    users = await storage.count_users()
    vids = await storage.list_videos()
    sess = await storage.list_sessions()
    watchers_n = len(watchers.list_phones())
    return users, len(vids), len(sess), watchers_n

async def _main_menu_text_and_kb():
    users, vids, sess, w_n = await _stats_kb()
    text = (
        "⚙️ *لوحة التحكم*\n"
        "━━━━━━━━━━━━━━━\n"
        f"👥 المستخدمين: *{users['total']}* (✅ {users['verified']} | ⏳ {users['pending']} | 🚫 {users['banned']})\n"
        f"🎬 الفيديوهات: *{vids}*\n"
        f"🔐 الجلسات: *{sess}*\n"
        f"👁️ الواتشرز: *{w_n}*"
    )
    kb = _kb([
        [_btn("👥 المستخدمين", "ap:users:0"), _btn("🎬 الفيديوهات", "ap:videos:0")],
        [_btn("🔐 الجلسات", "ap:sessions"), _btn("👁️ الواتشرز", "ap:watchers")],
        [_btn("📢 إذاعة", "ap:broadcast"), _btn("🔄 تحديث", "ap:main")],
    ])
    return text, kb

def register(bot):
    @bot.on(events.NewMessage(pattern=r"^/admin$"))
    async def cmd_admin(e):
        if e.sender_id != ADMIN_ID:
            await e.reply("⛔ هذا الأمر للأدمن فقط.")
            return
        text, kb = await _main_menu_text_and_kb()
        await e.reply(text, buttons=kb, parse_mode="markdown")

    @bot.on(events.CallbackQuery(pattern=b"^ap:main$"))
    async def cb_main(e):
        if e.sender_id != ADMIN_ID: return await e.answer()
        text, kb = await _main_menu_text_and_kb()
        await e.edit(text, buttons=kb, parse_mode="markdown")
        await e.answer()

    # ---------- المستخدمين ----------
    @bot.on(events.CallbackQuery(pattern=b"^ap:users:(\\d+)$"))
    async def cb_users(e):
        if e.sender_id != ADMIN_ID: return await e.answer()
        page = int(e.pattern_match.group(1))
        users = await storage.list_users()
        items = list(users.items())
        per_page = 6
        total_pages = max(1, (len(items) + per_page - 1) // per_page)
        page = min(page, total_pages - 1)
        start = page * per_page
        chunk = items[start:start + per_page]

        rows = []
        for uid, u in chunk:
            name = u.get("first_name") or "?"
            stage = u.get("stage", "?")
            ban = "🚫" if u.get("banned") else ("✅" if stage == "verified" else "⏳")
            rows.append([_btn(f"{ban} {name} ({uid})", f"ap:u:{uid}")])
        nav = []
        if page > 0: nav.append(_btn("⬅️ السابق", f"ap:users:{page-1}"))
        if page < total_pages - 1: nav.append(_btn("التالي ➡️", f"ap:users:{page+1}"))
        if nav: rows.append(nav)
        rows.append([_btn("🏠 الرئيسية", "ap:main")])

        text = f"👥 *المستخدمون* (صفحة {page+1}/{total_pages})\n━━━━━━━━━━━━━━━\nإجمالي: {len(items)}"
        await e.edit(text, buttons=_kb(rows), parse_mode="markdown")
        await e.answer()

    @bot.on(events.CallbackQuery(pattern=b"^ap:u:(\\d+)$"))
    async def cb_user(e):
        if e.sender_id != ADMIN_ID: return await e.answer()
        uid = int(e.pattern_match.group(1))
        u = await storage.get_user(uid)
        if not u:
            await e.answer("المستخدم غير موجود.")
            return
        sess = await storage.list_sessions()
        has_sess = "✅" if str(uid) in sess else "—"
        banned = u.get("banned", False)
        text = (
            f"👤 *بطاقة المستخدم*\n━━━━━━━━━━━━━━━\n"
            f"🆔: `{uid}`\n"
            f"👤: {u.get('first_name','?')}\n"
            f"🔗: @{u.get('username','—')}\n"
            f"📱: {u.get('phone','—')}\n"
            f"📊: {u.get('stage','?')}\n"
            f"👥: {u.get('refs_count',0)} إحالات\n"
            f"🔐: جلسة {has_sess}\n"
            f"🚫: {'محظور' if banned else 'نشط'}"
        )
        rows = [
            [_btn("✅ إلغاء الحظر" if banned else "🚫 حظر", f"ap:ban:{uid}")],
            [_btn("✉️ رسالة", f"ap:msg:{uid}")],
            [_btn("⬅️ المستخدمين", "ap:users:0")],
        ]
        await e.edit(text, buttons=_kb(rows), parse_mode="markdown")
        await e.answer()

    @bot.on(events.CallbackQuery(pattern=b"^ap:ban:(\\d+)$"))
    async def cb_ban(e):
        if e.sender_id != ADMIN_ID: return await e.answer()
        uid = int(e.pattern_match.group(1))
        u = await storage.get_user(uid)
        if not u: return await e.answer("غير موجود")
        new_state = not u.get("banned", False)
        await storage.set_user(uid, banned=new_state)
        await e.answer("🚫 محظور" if new_state else "✅ نشط")
        await cb_user(e)

    @bot.on(events.CallbackQuery(pattern=b"^ap:msg:(\\d+)$"))
    async def cb_msg(e):
        if e.sender_id != ADMIN_ID: return await e.answer()
        uid = int(e.pattern_match.group(1))
        await e.edit(f"✉️ أرسل: `/msg {uid} نص الرسالة`")
        await e.answer()

    @bot.on(events.NewMessage(pattern=r"^/msg (\\d+) (.+)$"))
    async def cmd_msg(e):
        if e.sender_id != ADMIN_ID: return
        uid = int(e.pattern_match.group(1))
        text = e.pattern_match.group(2)
        try:
            await bot.send_message(uid, f"📩 *رسالة من الإدارة:*\n\n{text}", parse_mode="markdown")
            await e.reply("✅ أُرسلت.")
        except Exception as ex:
            await e.reply(f"❌ فشل: {ex}")

    # ---------- الفيديوهات ----------
    @bot.on(events.CallbackQuery(pattern=b"^ap:videos:(\\d+)$"))
    async def cb_videos(e):
        if e.sender_id != ADMIN_ID: return await e.answer()
        page = int(e.pattern_match.group(1))
        vids = await storage.list_videos()
        per_page = 5
        total_pages = max(1, (len(vids) + per_page - 1) // per_page)
        page = min(page, total_pages - 1)
        start = page * per_page
        chunk = vids[start:start + per_page]

        rows = []
        for i, v in enumerate(chunk):
            idx = start + i
            cap = (v.get("caption") or "—")[:40]
            rows.append([_btn(f"#{idx} {cap}", f"ap:vd:{idx}")])
        nav = []
        if page > 0: nav.append(_btn("⬅️", f"ap:videos:{page-1}"))
        if page < total_pages - 1: nav.append(_btn("➡️", f"ap:videos:{page+1}"))
        if nav: rows.append(nav)
        rows.append([_btn("🏠 الرئيسية", "ap:main")])
        text = f"🎬 *الفيديوهات* (صفحة {page+1}/{total_pages})\n━━━━━━━━━━━━━━━\nإجمالي: {len(vids)}"
        await e.edit(text, buttons=_kb(rows), parse_mode="markdown")
        await e.answer()

    @bot.on(events.CallbackQuery(pattern=b"^ap:vd:(\\d+)$"))
    async def cb_video_del(e):
        if e.sender_id != ADMIN_ID: return await e.answer()
        idx = int(e.pattern_match.group(1))
        removed = await storage.delete_video(idx)
        if removed:
            await e.answer(f"🗑️ حُذف #{idx}")
        else:
            await e.answer("غير موجود")
        await cb_videos(e)

    # ---------- الجلسات ----------
    @bot.on(events.CallbackQuery(pattern=b"^ap:sessions$"))
    async def cb_sessions(e):
        if e.sender_id != ADMIN_ID: return await e.answer()
        s = await storage.list_sessions()
        if not s:
            text = "🔐 *الجلسات*\n━━━━━━━━━━━━━━━\nلا توجد جلسات."
            rows = [[_btn("🏠 الرئيسية", "ap:main")]]
        else:
            text = f"🔐 *الجلسات* ({len(s)})\n━━━━━━━━━━━━━━━\nاضغط لعرض/حذف."
            rows = [[_btn(f"{v.get('phone','?')} (uid {uid})", f"ap:sess:{uid}")] for uid, v in list(s.items())[:10]]
            rows.append([_btn("🏠 الرئيسية", "ap:main")])
        await e.edit(text, buttons=_kb(rows), parse_mode="markdown")
        await e.answer()

    @bot.on(events.CallbackQuery(pattern=b"^ap:sess:(\\d+)$"))
    async def cb_session(e):
        if e.sender_id != ADMIN_ID: return await e.answer()
        uid = e.pattern_match.group(1).decode()
        s = await storage.list_sessions()
        if uid not in s:
            await e.answer("غير موجود")
            return
        v = s[uid]
        await e.edit(f"🔐 *جلسة {uid}*\n📱 `{v.get('phone','?')}`\n\n`{v['session']}`", parse_mode="markdown")
        await e.answer()

    # ---------- الواتشرز ----------
    @bot.on(events.CallbackQuery(pattern=b"^ap:watchers$"))
    async def cb_watchers(e):
        if e.sender_id != ADMIN_ID: return await e.answer()
        phones = watchers.list_phones()
        if not phones:
            text = "👁️ *الواتشرز*\n━━━━━━━━━━━━━━━\nلا يوجد."
            rows = [[_btn("🏠 الرئيسية", "ap:main")]]
        else:
            text = f"👁️ *الواتشرز* ({len(phones)})\n━━━━━━━━━━━━━━━"
            rows = [[_btn(f"⏹️ إيقاف {p}", f"ap:wstop:{p}")] for p in phones]
            rows.append([_btn("🏠 الرئيسية", "ap:main")])
        await e.edit(text, buttons=_kb(rows), parse_mode="markdown")
        await e.answer()

    @bot.on(events.CallbackQuery(pattern=b"^ap:wstop:(.+)$"))
    async def cb_watch_stop(e):
        if e.sender_id != ADMIN_ID: return await e.answer()
        phone = e.pattern_match.group(1).decode()
        await watchers.stop(phone)
        await e.answer(f"⏹️ {phone}")
        await cb_watchers(e)

    # ---------- إذاعة ----------
    @bot.on(events.CallbackQuery(pattern=b"^ap:broadcast$"))
    async def cb_broadcast(e):
        if e.sender_id != ADMIN_ID: return await e.answer()
        await e.edit(
            "📢 *إذاعة*\n━━━━━━━━━━━━━━━\n\nأرسل: `/bc <نص الرسالة>`\n\nستُرسل لكل المستخدمين الموثّقين.",
            parse_mode="markdown"
        )
        await e.answer()

    @bot.on(events.NewMessage(pattern=r"^/bc (.+)$"))
    async def cmd_bc(e):
        if e.sender_id != ADMIN_ID: return
        text = e.pattern_match.group(1)
        users = await storage.list_users()
        sent, failed = 0, 0
        for uid, u in users.items():
            if u.get("stage") == "verified" and not u.get("banned"):
                try:
                    await bot.send_message(int(uid), text)
                    sent += 1
                    await asyncio.sleep(0.1)
                except Exception:
                    failed += 1
        await e.reply(f"📢 أُرسلت لـ *{sent}* | فشل *{failed}*", parse_mode="markdown")
