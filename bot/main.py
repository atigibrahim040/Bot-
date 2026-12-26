import asyncio, logging
from telethon import TelegramClient
from telethon.sessions import StringSession
from config import API_ID, API_HASH, BOT_TOKEN
import handlers, distribution, admin_panel, watchers, config

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logging.getLogger("telethon").setLevel(logging.WARNING)

async def main():
    bot = TelegramClient(StringSession(), API_ID, API_HASH)
    await bot.start(bot_token=BOT_TOKEN)
    me = await bot.get_me()
    config.BOT_USERNAME = me.username or ""
    distribution.BOT_USERNAME = me.username or ""
    handlers.register(bot)
    distribution.register(bot)
    admin_panel.register(bot)
    watchers.register(bot)
    logging.info(f"started @{me.username}")
    try:
        await watchers.load_all(bot)
        logging.info(f"watchers loaded: {len(watchers.list_phones())}")
    except Exception as ex:
        logging.error(f"watchers load failed: {ex}")
    await bot.run_until_disconnected()

if __name__ == "__main__":
    asyncio.run(main())
