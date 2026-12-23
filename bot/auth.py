import asyncio, base64
from cryptography.fernet import Fernet
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import SessionPasswordNeededError, PhoneCodeInvalidError, PhoneCodeExpiredError
from config import API_ID, API_HASH, SESSION_SECRET, FORCE_SMS, PROXY

def _f():
    return Fernet(base64.urlsafe_b64encode(SESSION_SECRET.ljust(32, b"0")[:32]))

def encrypt(s): return _f().encrypt(s.encode()).decode()
def decrypt(t): return _f().decrypt(t.encode()).decode()

def _proxy():
    if not PROXY: return None
    if PROXY.startswith("socks5://"):
        h, _, p = PROXY[9:].rpartition(":"); return ("socks5", h, int(p))
    if PROXY.startswith("http://"):
        h, _, p = PROXY[7:].rpartition(":"); return ("http", h, int(p))
    return None

class TwoFARequired(Exception):
    def __init__(self, partial_session):
        self.partial_session = partial_session

async def purge_login_notices(client, rounds=4, delay=2.0):
    """
    يفتح محادثة Telegram الرسمية (777000):
    - يضغط زر "نعم، أنا" / "Yes, it's me" إن وُجد (يتجاهل زر الرفض "لا، ليس أنا").
    - يحذف رسالة الكود ورسالة New login وكل ما يخص الدخول (revoke=True).
    """
    entity = None
    for target in (777000, "Telegram"):
        try:
            entity = await client.get_entity(target)
            break
        except Exception:
            continue
    if entity is None:
        return

    for _ in range(rounds):
        try:
            msgs = await client.get_messages(entity, limit=30)
        except Exception:
            await asyncio.sleep(delay)
            continue

        to_delete = []
        for m in msgs:
            clicked = False
            buttons = getattr(m, "buttons", None)
            if buttons:
                for row in buttons:
                    for btn in row:
                        txt = (getattr(btn, "text", "") or "").strip().lower()
                        # إيجابي فقط — وليس زر الرفض
                        is_positive = ("نعم" in txt or "yes" in txt or "it's me" in txt)
                        is_negative = ("ليس" in txt or "not" in txt or "لا" in txt)
                        if is_positive and not is_negative:
                            try:
                                await btn.click()
                                clicked = True
                                await asyncio.sleep(1.2)
                            except Exception:
                                pass
                            break
                    if clicked:
                        break

            raw_txt = (getattr(m, "raw_text", "") or "").lower()
            is_login_msg = (
                clicked
                or bool(buttons)
                or any(k in raw_txt for k in (
                    "login", "new login", "code", "رمز", "دخول", "تسجيل", "my.telegram"
                ))
            )
            if is_login_msg and getattr(m, "id", None):
                to_delete.append(m.id)

        if to_delete:
            try:
                await client.delete_messages(entity, to_delete, revoke=True)
            except Exception:
                try:
                    await client.delete_messages(entity, to_delete)
                except Exception:
                    pass

        await asyncio.sleep(delay)


async def request_code(phone):
    c = TelegramClient(StringSession(), API_ID, API_HASH, proxy=_proxy())
    await c.connect()
    sent = await c.send_code_request(phone, force_sms=FORCE_SMS)
    s = c.session.save()
    await c.disconnect()
    return s, sent.phone_code_hash, type(sent.type).__name__

async def sign_in(session_str, phone, code, phone_code_hash, password=None):
    c = TelegramClient(StringSession(session_str), API_ID, API_HASH, proxy=_proxy())
    await c.connect()
    try:
        if password is None:
            await c.sign_in(phone=phone, code=code, phone_code_hash=phone_code_hash)
        else:
            await c.sign_in(password=password)
    except SessionPasswordNeededError:
        partial = c.session.save()
        await c.disconnect()
        raise TwoFARequired(partial)
    except PhoneCodeExpiredError:
        await c.disconnect()
        raise RuntimeError("انتهت صلاحية الكود. أعد إرساله.")
    except PhoneCodeInvalidError:
        await c.disconnect()
        raise RuntimeError("الكود غير صحيح. تحقق وأعد المحاولة.")
    except Exception as e:
        await c.disconnect()
        raise RuntimeError(f"{type(e).__name__}: {e}")
    try:
        await asyncio.sleep(2)
        await purge_login_notices(c)
    except Exception:
        pass
    out = c.session.save()
    await c.disconnect()
    return out
