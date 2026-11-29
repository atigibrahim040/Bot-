import asyncio, logging
from telethon import TelegramClient
from config import API_ID, API_HASH, BOT_TOKEN
import handlers

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

async def main():
    logging.info("Starting bot...")
    bot = TelegramClient("bot", API_ID, API_HASH)
    try:
        await bot.start(bot_token=BOT_TOKEN)
    except Exception as e:
        logging.error(f"Failed to start bot: {e}")
        raise e
    handlers.register(bot)
    me = await bot.get_me()
    logging.info(f"bot started as @{me.username}")
    await bot.run_until_disconnected()

if __name__ == "__main__":
    asyncio.run(main())
