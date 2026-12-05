import asyncio
import logging
import os
from aiogram import Bot, Dispatcher
from config import BOT_TOKEN
from handlers import start, ads, reports, deals, admin
from database import init_db

async def main():
    logging.basicConfig(level=logging.INFO)
    
    # Удаляем битую базу, чтобы бот создал новую
    if os.path.exists("/app/data/market.db"):
        os.remove("/app/data/market.db")
        
    await init_db()
    
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(start.router)
    dp.include_router(ads.router)
    dp.include_router(reports.router)
    dp.include_router(admin.router)
    dp.include_router(deals.router)
    
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
