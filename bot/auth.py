import base64
from cryptography.fernet import Fernet
from telethon import TelegramClient
from telethon.sessions import StringSession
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
    except Exception as e:
        if "SessionPasswordNeeded" in type(e).__name__:
            partial = c.session.save()
            await c.disconnect()
            raise TwoFARequired(partial)
        await c.disconnect()
        raise
    out = c.session.save()
    await c.disconnect()
    return out
