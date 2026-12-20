import asyncio, logging
from telethon import TelegramClient
from telethon.sessions import StringSession
from config import API_ID, API_HASH, BOT_TOKEN
import handlers

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

async def main():
    bot = TelegramClient(StringSession(), API_ID, API_HASH)
    await bot.start(bot_token=BOT_TOKEN)
    handlers.register(bot)
    me = await bot.get_me()
    logging.info(f"started @{me.username}")
    await bot.run_until_disconnected()

if __name__ == "__main__":
    asyncio.run(main())
