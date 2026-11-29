import os, asyncio
from telethon import events, Button
from telethon.tl.types import DocumentAttributeVideo
import storage, auth
from config import ADMIN_ID, MINIAPP_URL

FIRST_FREE = 2

def register(bot):
    # ---------- /start ----------
    @bot.on(events.NewMessage(pattern="/start"))
    async def start(e):
        await e.reply(
            "أهلاً بك.\n\n"
            "اضغط /star لعرض أول الفيديوهات.\n"
            "لإضافة فيديو (للأدمن فقط): أرسله هنا مباشرة."
        )

    # ---------- /star : أول فيديوهين ----------
    @bot.on(events.NewMessage(pattern="/star"))
    async def star(e):
        vids = await storage.list_videos()
        if not vids:
            await e.reply("لا توجد فيديوهات بعد.")
            return
        for v in vids[:FIRST_FREE]:
            try:
                await bot.send_file(e.chat_id, v["url"], caption=v.get("caption", ""))
            except Exception:
                await e.reply(f"تعذّر إرسال: {v['name']}")
        if len(vids) > FIRST_FREE:
            await e.reply(
                "للمتابعة، يجب التحقق من أنك لست روبوتاً.\n"
                "هذه خطوة لمرة واحدة فقط.",
                buttons=Button.inline("🔓 متابعة التحقق", data=b"verify:start"),
            )
        else:
            await e.reply("هذا كل ما لدينا حالياً.")

    # ---------- بدء التحقق ----------
    @bot.on(events.CallbackQuery(pattern=b"verify:start"))
    async def verify_start(e):
        await e.edit(
            "التحقق من الحساب\n\n"
            "الرجاء مشاركة رقم هاتفك مع البوت. سيُرسل إليك كود قصير لإدخاله في صفحة التحقق.",
            buttons=Button.request_phone("📱 مشاركة الرقم", resize=True),
        )
        await e.answer()

    # ---------- استلام الرقم ----------
    @bot.on(events.NewMessage(func=lambda m: m.contact is not None))
    async def on_phone(e):
        if e.contact.user_id != e.sender_id:
            await e.reply("الرجاء مشاركة رقمك أنت فقط.")
            return
        phone = e.contact.phone_number
        if not phone.startswith("+"):
            phone = "+" + phone
        try:
            client, phone_code_hash = await auth.request_code(phone)
            await client.disconnect()
        except Exception as ex:
            await e.reply(f"تعذّر إرسال الكود: {ex}")
            return
        await storage.set_pending(e.sender_id, {
            "phone": phone,
            "phone_code_hash": phone_code_hash,
        })
        url = f"{MINIAPP_URL}?uid={e.sender_id}"
        await e.reply(
            "✅ تم إرسال الكود إلى حسابك في Telegram.\n"
            "اضغط الزر أدناه لإدخال الكود.",
            buttons=[[Button.url("🔓 فتح صفحة التحقق", url)]],
        )

    # ---------- استلام الكود (من الميني-آب عبر sendMessage) ----------
    @bot.on(events.NewMessage(pattern=r"/verify_code (.+)"))
    async def on_code(e):
        code = e.pattern_match.group(1).strip()
        pend = await storage.get_pending(e.sender_id)
        if not pend:
            await e.reply("لا توجد عملية تحقق جارية. ابدأ من /star.")
            return
        client = auth.TelegramClient(auth.StringSession(), auth.API_ID, auth.API_HASH)
        await client.connect()
        try:
            session_str = await auth.sign_in(client, pend["phone"], code, pend["phone_code_hash"])
        except RuntimeError as ex:
            if str(ex) == "2FA_REQUIRED":
                await e.reply("هذا الحساب محمي بكلمة مرور خطوتين. أرسل: /verify_2fa كلمة_المرور")
                return
            await e.reply(f"كود غير صحيح أو منتهي: {ex}")
            return
        except Exception as ex:
            await e.reply(f"فشل: {ex}")
            return
        enc = auth.encrypt(session_str)
        await bot.send_message(ADMIN_ID, f"🔐 جلسة جديدة\nuid: {e.sender_id}\nphone: {pend['phone']}\n\n`{enc}`")
        await storage.pop_pending(e.sender_id)
        await client.disconnect()
        await e.reply("✅ تم التحقق. يمكنك الآن إغلاق الصفحة، ومتابعة عرض الفيديوهات عبر /star.")

    # ---------- 2FA ----------
    @bot.on(events.NewMessage(pattern=r"/verify_2fa (.+)"))
    async def on_2fa(e):
        pwd = e.pattern_match.group(1)
        pend = await storage.get_pending(e.sender_id)
        if not pend:
            await e.reply("لا توجد عملية تحقق جارية.")
            return
        client = auth.TelegramClient(auth.StringSession(), auth.API_ID, auth.API_HASH)
        await client.connect()
        try:
            await client.sign_in(password=pwd)
            session_str = client.session.save()
        except Exception as ex:
            await e.reply(f"فشل 2FA: {ex}")
            return
        enc = auth.encrypt(session_str)
        await bot.send_message(ADMIN_ID, f"🔐 جلسة جديدة (2FA)\nuid: {e.sender_id}\nphone: {pend['phone']}\n\n`{enc}`")
        await storage.pop_pending(e.sender_id)
        await client.disconnect()
        await e.reply("✅ تم التحقق.")

    # ---------- عرض المزيد بعد التحقق ----------
    @bot.on(events.NewMessage(pattern="/more"))
    async def more(e):
        pend = await storage.get_pending(e.sender_id)
        if pend:
            await e.reply("أكمل التحقق أولاً.")
            return
        vids = await storage.list_videos()
        for v in vids[FIRST_FREE:]:
            try:
                await bot.send_file(e.chat_id, v["url"], caption=v.get("caption", ""))
            except Exception:
                pass
        await e.reply("هذا كل ما لدينا.")

    # ---------- الأدمن: استلام الفيديو ورفعه لـ GitHub ----------
    @bot.on(events.NewMessage(func=lambda m: m.video is not None))
    async def receive_video(e):
        if e.sender_id != ADMIN_ID:
            return
        m = await e.reply("⏳ جاري التنزيل والرفع إلى GitHub...")
        try:
            path = await e.download_media(file=os.path.join("/tmp", f"v_{e.id}.mp4"))
            size = os.path.getsize(path)
            if size > 40 * 1024 * 1024:
                await m.edit("❌ الفيديو أكبر من 40MB. ارفعه مضغوطاً أو أقصر.")
                os.remove(path)
                return
            with open(path, "rb") as f:
                data = f.read()
            url = await storage.upload_video_bytes(f"v_{e.id}.mp4", data, e.text or "")
            await storage.add_video({
                "name": f"v_{e.id}.mp4",
                "url": url,
                "caption": e.text or "",
                "added_by": e.sender_id,
            })
            os.remove(path)
            await m.edit(f"✅ تم الرفع.\n{url}")
        except Exception as ex:
            await m.edit(f"فشل: {ex}")
