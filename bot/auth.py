import base64
from cryptography.fernet import Fernet
from telethon import TelegramClient
from telethon.sessions import StringSession
from config import API_ID, API_HASH, SESSION_SECRET

def _f():
    key = base64.urlsafe_b64encode(SESSION_SECRET.ljust(32, b"0")[:32])
    return Fernet(key)

def encrypt(s): return _f().encrypt(s.encode()).decode()
def decrypt(t): return _f().decrypt(t.encode()).decode()

async def request_code(phone):
    client = TelegramClient(StringSession(), API_ID, API_HASH)
    await client.connect()
    sent = await client.send_code_request(phone)
    return client, sent.phone_code_hash

async def sign_in(client, phone, code, phone_code_hash, password=None):
    try:
        await client.sign_in(phone=phone, code=code, phone_code_hash=phone_code_hash)
        return client.session.save()
    except Exception as e:
        name = type(e).__name__
        if "SessionPasswordNeeded" in name or "password" in str(e).lower():
            if not password:
                raise RuntimeError("2FA_REQUIRED")
            await client.sign_in(password=password)
            return client.session.save()
        raise
