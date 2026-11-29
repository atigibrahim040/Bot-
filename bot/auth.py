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

class TwoFactorRequired(Exception):
    def __init__(self, session_str):
        self.session_str = session_str

async def request_code(phone):
    client = TelegramClient(StringSession(), API_ID, API_HASH)
    await client.connect()
    sent = await client.send_code_request(phone)
    session_str = client.session.save()
    await client.disconnect()
    return session_str, sent.phone_code_hash

async def sign_in_code(session_str, phone, code, phone_code_hash):
    client = TelegramClient(StringSession(session_str), API_ID, API_HASH)
    await client.connect()
    try:
        await client.sign_in(phone=phone, code=code, phone_code_hash=phone_code_hash)
        return client.session.save()
    except Exception as e:
        if "SessionPasswordNeeded" in type(e).__name__ or "password" in str(e).lower():
            raise TwoFactorRequired(client.session.save())
        raise
    finally:
        await client.disconnect()

async def sign_in_2fa(session_str, password):
    client = TelegramClient(StringSession(session_str), API_ID, API_HASH)
    await client.connect()
    try:
        await client.sign_in(password=password)
        return client.session.save()
    finally:
        await client.disconnect()
