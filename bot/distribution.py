import logging
from telethon import events, Button
from telethon.tl import types
from telethon.tl.functions.channels import GetParticipantRequest
import storage
from config import ADMIN_ID, FORCE_JOIN_CHANNEL

log = logging.getLogger("distribution")
BOT_USERNAME = ""

async def is_member(bot, channel, user_id):
    try:
        await bot(GetParticipantRequest(channel, user_id))
        return True
    except Exception:
        return False

def ref_link(uid):
    return f"https://t.me/{BOT_USERNAME}?start=ref_{uid}"

def share_link(uid):
    import urllib.parse
    inner = ref_link(uid)
    text = "🎬 شاهد الفيديوهات على هذا البوت"
    return f"https://t.me/share/url?url={urllib.parse.quote(inner)}&text={urllib.parse.quote(text)}"

async def record_referral(uid, ref_by):
    if not ref_by or ref_by == uid:
        return
    user = await storage.get_user(uid)
    if user and (user.get("ref_by") or user.get("stage") == "verified"):
        return
    await storage.set_user(uid, ref_by=ref_by)
    await storage.increment_ref(ref_by)

async def notify_referrer(bot, uid):
    user = await storage.get_user(uid)
    if not user: return
    ref_by = user.get("ref_by")
    if not ref_by: return
    try:
        name = user.get("first_name") or "صديق"
        await bot.send_message(
            int(ref_by),
            f"🎉 صديقك *{name}* تحقق من حسابه!\n\nإحالاتك تزداد — استمر بالمشاركة 🚀",
            parse_mode="markdown"
        )
    except Exception as ex:
        log.error(f"notify_referrer: {ex}")

async def send_share_prompt(bot, uid):
    if not BOT_USERNAME:
        return
    kb = types.ReplyInlineMarkup(rows=[
        types.KeyboardButtonRow(buttons=[
            types.KeyboardButtonUrl("📤 شارك البوت", share_link(uid))
        ])
    ])
    await bot.send_message(
        uid,
        "📤 *شارك البوت مع أصدقائك*\n\nكل من ينضم عبر رابطك يزداد عدّاد إحالاتك. "
        "استخدم `/ref` لرؤية رابطك المخصص.",
        buttons=kb,
        parse_mode="markdown"
    )

def register(bot):
    @bot.on(events.NewMessage(pattern=r"^/ref$"))
    async def cmd_ref(e):
        uid = e.sender_id
        user = await storage.get_user(uid) or {}
        count = user.get("refs_count", 0)
        link = ref_link(uid)
        await e.reply(
            f"🔗 *رابط الإحالة الخاص بك:*\n`{link}`\n\n"
            f"👥 عدد الإحالات: *{count}*\n\n"
            f"كل من ينضم عبر رابطك يزيد عدّادك.",
            parse_mode="markdown"
        )
        if BOT_USERNAME:
            kb = types.ReplyInlineMarkup(rows=[types.KeyboardButtonRow(buttons=[
                types.KeyboardButtonUrl("📤 مشاركة", share_link(uid))
            ])])
            await e.reply("اضغط للمشاركة:", buttons=kb)
